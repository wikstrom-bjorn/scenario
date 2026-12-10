use cap_fs_ext::{DirExt, FollowSymlinks, OpenOptionsFollowExt, OpenOptionsMaybeDirExt};
#[cfg(unix)]
use cap_fs_ext::OpenOptionsExt;
use cap_std::ambient_authority;
use cap_std::fs::{Dir, DirBuilder, File, OpenOptions};
#[cfg(unix)]
use cap_std::fs::DirBuilderExt;
#[cfg(windows)]
use cap_fs_ext::OsMetadataExt;
use serde::Serialize;
use std::fs::{self};
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

#[derive(Serialize)]
pub struct ProjectSummary {
    id: String,
    review_status: String,
}

#[derive(Serialize)]
pub struct ProjectData {
    id: String,
    content: String,
}

pub fn validate_id(id: &str) -> Result<(), String> {
    if id.is_empty()
        || id.len() > 64
        || !id.as_bytes()[0].is_ascii_alphanumeric()
        || !id
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_')
    {
        return Err("ID must start with an ASCII letter or digit and contain only ASCII letters, digits, '-' or '_' (maximum 64 bytes)".into());
    }
    Ok(())
}

fn project_dir_under(base: &Path) -> PathBuf {
    base.join("scenario-workbench/projects")
}

fn data_dir() -> Result<PathBuf, String> {
    let base = directories::BaseDirs::new().ok_or("Local data directory is unavailable")?;
    let path = base.data_local_dir();
    if !path.is_absolute() {
        return Err("Local data directory must be absolute".into());
    }
    Ok(project_dir_under(path))
}

fn project_path(id: &str) -> Result<PathBuf, String> {
    validate_id(id)?;
    Ok(data_dir()?.join(format!("{id}.toml")))
}

fn project_file(id: &str) -> Result<File, String> {
    project_file_in(&data_dir()?, id)
}

fn snapshot_project(id: &str) -> Result<(tempfile::TempDir, PathBuf), String> {
    let mut source = project_file(id)?;
    // The CLI accepts a pathname, so give it a private, immutable copy of the
    // already-open inode rather than reopening the mutable project pathname.
    let private = tempfile::tempdir().map_err(|e| e.to_string())?;
    let snapshot = private.path().join("project.toml");
    let mut output = fs::File::create(&snapshot).map_err(|e| e.to_string())?;
    io::copy(&mut source, &mut output).map_err(|e| e.to_string())?;
    output.sync_all().map_err(|e| e.to_string())?;
    Ok((private, snapshot))
}

// Trust the OS local-data anchor, but walk both app-owned components through
// directory handles. Never create or open an app component through a symlink.
fn open_directory(path: &Path, create: bool) -> io::Result<Dir> {
    let projects = path.file_name().ok_or_else(|| io::Error::other("Missing project directory"))?;
    let app = path.parent().and_then(Path::file_name)
        .ok_or_else(|| io::Error::other("Missing application directory"))?;
    let base = path.parent().and_then(Path::parent)
        .ok_or_else(|| io::Error::other("Missing data directory"))?;
    if create {
        // The OS data-local base is the ambient trust anchor, not an app-owned component.
        fs::create_dir_all(base)?;
    }
    let mut dir = Dir::open_ambient_dir(base, ambient_authority())?;
    let mut builder = DirBuilder::new();
    #[cfg(unix)]
    builder.mode(0o700);
    for name in [app, projects] {
        if create {
            match dir.create_dir_with(name, &builder) {
                Ok(()) => (),
                Err(error) if error.kind() == io::ErrorKind::AlreadyExists => (),
                Err(error) => return Err(error),
            }
        }
        #[cfg(windows)]
        reject_reparse(&dir.symlink_metadata(name)?)?;
        dir = dir.open_dir_nofollow(name)?;
        #[cfg(windows)]
        reject_reparse(&dir.dir_metadata()?)?;
    }
    Ok(dir)
}

#[cfg(windows)]
fn reject_reparse(metadata: &cap_std::fs::Metadata) -> io::Result<()> {
    if metadata.file_attributes() & 0x400 != 0 {
        return Err(io::Error::other("Reparse point in project store"));
    }
    Ok(())
}

fn open_regular(dir: &Dir, name: &str) -> io::Result<File> {
    #[cfg(windows)]
    reject_reparse(&dir.symlink_metadata(name)?)?;
    let mut options = OpenOptions::new();
    options.read(true).follow(FollowSymlinks::No);
    let file = dir.open_with(name, &options)?;
    if !file.metadata()?.is_file() {
        return Err(io::Error::other("Not a regular project file"));
    }
    #[cfg(windows)]
    reject_reparse(&file.metadata()?)?;
    Ok(file)
}

fn project_file_in(dir: &Path, id: &str) -> Result<File, String> {
    validate_id(id)?;
    let directory = open_directory(dir, false).map_err(|e| e.to_string())?;
    open_regular(&directory, &format!("{id}.toml"))
        .map_err(|e| format!("{}: {e}", dir.join(format!("{id}.toml")).display()))
}

fn repo_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .parent()
        .unwrap()
        .to_path_buf()
}

fn venv_python_for(root: &Path, windows: bool) -> PathBuf {
    if windows {
        root.join(".venv/Scripts/python.exe")
    } else {
        root.join(".venv/bin/python")
    }
}

fn fallback_python_for(windows: bool) -> &'static str {
    if windows { "python" } else { "python3" }
}

fn python_command() -> Command {
    let root = repo_root();
    let python = venv_python_for(&root, cfg!(windows));
    let source = root.join("backend/src");
    let path = match std::env::var_os("PYTHONPATH") {
        Some(existing) if !existing.is_empty() => {
            let mut paths = vec![source.clone()];
            paths.extend(std::env::split_paths(&existing));
            std::env::join_paths(paths).unwrap_or_else(|_| source.into_os_string())
        }
        _ => source.into_os_string(),
    };
    let usable_venv = python.is_file()
        && Command::new(&python)
            .args(["-c", "import scenario_core.cli"])
            .current_dir(&root)
            .env("PYTHONPATH", &path)
            .output()
            .is_ok_and(|output| output.status.success());
    let mut cmd = if usable_venv {
        Command::new(python)
    } else {
        Command::new(fallback_python_for(cfg!(windows)))
    };
    cmd.current_dir(root)
        .env("PYTHONPATH", path)
        .args(["-m", "scenario_core.cli"]);
    cmd
}

fn execute(args: &[&str]) -> Result<String, String> {
    let output: Output = python_command()
        .args(args)
        .output()
        .map_err(|e| format!("Could not start Python: {e}"))?;
    if !output.status.success() {
        let error = String::from_utf8_lossy(&output.stderr);
        return Err(format!(
            "Scenario CLI failed ({}): {}",
            output.status,
            error.trim()
        ));
    }
    String::from_utf8(output.stdout).map_err(|e| format!("Invalid UTF-8 CLI output: {e}"))
}

fn sync_directory(dir: &Dir) -> io::Result<()> {
    #[cfg(unix)]
    {
        let mut options = OpenOptions::new();
        options.read(true).maybe_dir(true);
        dir.open_with(".", &options)?.sync_all()
    }
    #[cfg(not(unix))]
    { let _ = dir; Ok(()) } // Windows does not support syncing directory handles.
}

// A fresh name is created exclusively under the held directory capability.
// A hard link publishes new projects without replacing an existing name;
// rename publishes saves as one complete-file replacement.
fn publish_with(
    dir: &Dir,
    name: &str,
    replace: bool,
    write: impl FnOnce(&mut File) -> io::Result<()>,
) -> io::Result<()> {
    let staged_name = format!(".stage-{}.tmp", uuid::Uuid::new_v4());
    let mut options = OpenOptions::new();
    options.write(true).create_new(true).follow(FollowSymlinks::No);
    #[cfg(unix)]
    options.mode(0o600);
    let mut staged = dir.open_with(&staged_name, &options)?;
    let result = (|| {
        write(&mut staged)?;
        staged.sync_all()?;
        drop(staged);
        if replace {
            #[cfg(windows)]
            reject_reparse(&dir.symlink_metadata(name)?)?;
            dir.rename(&staged_name, dir, name)?;
        } else {
            dir.hard_link(&staged_name, dir, name)?;
            dir.remove_file(&staged_name)?;
        }
        sync_directory(dir)
    })();
    if result.is_err() {
        let _ = dir.remove_file(&staged_name);
    }
    result
}

fn atomic_replace_with(
    path: &Path,
    write: impl FnOnce(&mut File) -> io::Result<()>,
) -> io::Result<()> {
    let parent = path.parent().ok_or_else(|| io::Error::other("Missing parent directory"))?;
    let name = path.file_name().and_then(|n| n.to_str())
        .ok_or_else(|| io::Error::other("Invalid file name"))?;
    let directory = open_directory(parent, false)?;
    publish_with(&directory, name, true, write)
}

pub fn list_projects() -> Result<Vec<ProjectSummary>, String> {
    list_projects_in(&data_dir()?)
}

fn list_projects_in(dir: &Path) -> Result<Vec<ProjectSummary>, String> {
    let directory = match open_directory(dir, false) {
        Ok(directory) => directory,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(Vec::new()),
        Err(error) => return Err(error.to_string()),
    };
    let mut projects = Vec::new();
    for entry in directory.entries().map_err(|e| e.to_string())? {
        let entry = entry.map_err(|e| e.to_string())?;
        let name = entry.file_name();
        let path = Path::new(&name);
        if !entry.file_type().map_err(|e| e.to_string())?.is_file()
            || path.extension().is_none_or(|ext| ext != "toml")
        {
            continue;
        }
        let Some(id) = path.file_stem().and_then(|s| s.to_str()) else {
            continue;
        };
        if validate_id(id).is_err() {
            continue;
        }
        let Ok(mut file) = open_regular(&directory, &format!("{id}.toml")) else {
            continue;
        }; // Entry may have been replaced.
        let mut content = String::new();
        file.read_to_string(&mut content)
            .map_err(|e| e.to_string())?;
        let status = match toml::from_str::<toml::Value>(&content) {
            Ok(value) => value
                .get("project")
                .and_then(|p| p.get("review_status"))
                .and_then(toml::Value::as_str)
                .unwrap_or("draft")
                .to_owned(),
            Err(_) => "invalid".to_owned(),
        };
        projects.push(ProjectSummary {
            id: id.into(),
            review_status: status,
        });
    }
    projects.sort_by(|a, b| a.id.cmp(&b.id));
    Ok(projects)
}

pub fn create_project(id: &str) -> Result<ProjectData, String> {
    let path = project_path(id)?;
    let directory = open_directory(path.parent().ok_or("Missing project directory")?, true)
        .map_err(|e| e.to_string())?;
    // The CLI writes its template into a private directory, not into the project store.
    let stage = tempfile::tempdir().map_err(|e| e.to_string())?;
    let staged_path = stage.path().join("project.toml");
    execute(&["init", &staged_path.to_string_lossy()])?;
    let template = fs::read_to_string(&staged_path).map_err(|e| e.to_string())?;
    let content = template.replacen(
        "project_id = \"change-me\"",
        &format!("project_id = \"{id}\""),
        1,
    );
    if content == template {
        return Err("CLI template is missing its project ID placeholder".into());
    }
    let state_content = content.replacen(
        "state_id = \"change-me-v1\"",
        &format!("state_id = \"{id}-v1\""),
        1,
    );
    if state_content == content {
        return Err("CLI template is missing its state ID placeholder".into());
    }
    let content = state_content;
    publish_with(&directory, &format!("{id}.toml"), false, |file| file.write_all(content.as_bytes()))
        .map_err(|e| e.to_string())?;
    Ok(ProjectData {
        id: id.into(),
        content,
    })
}

pub fn load_project(id: &str) -> Result<ProjectData, String> {
    let mut file = project_file(id)?;
    let mut content = String::new();
    file.read_to_string(&mut content)
        .map_err(|e| e.to_string())?;
    Ok(ProjectData {
        id: id.into(),
        content,
    })
}

pub fn save_project(id: &str, content: &str) -> Result<ProjectData, String> {
    project_file(id)?;
    let path = project_path(id)?;
    atomic_replace_with(&path, |f| f.write_all(content.as_bytes())).map_err(|e| e.to_string())?;
    Ok(ProjectData {
        id: id.into(),
        content: content.into(),
    })
}

pub fn validate_project(id: &str) -> Result<String, String> {
    let (_private, path) = snapshot_project(id)?;
    execute(&["validate", &path.to_string_lossy()])
}

pub fn run_analysis(id: &str, assumption_id: &str, kind: &str) -> Result<String, String> {
    let (_private, path) = snapshot_project(id)?;
    validate_id(assumption_id)?;
    if kind != "report" && kind != "compare" {
        return Err("kind must be report or compare".into());
    }
    let stage = tempfile::tempdir().map_err(|e| e.to_string())?;
    let output_path = stage.path().join(format!("{kind}.html"));
    execute(&[
        kind,
        &path.to_string_lossy(),
        assumption_id,
        "--output",
        &output_path.to_string_lossy(),
    ])?;
    fs::read_to_string(&output_path).map_err(|e| e.to_string())
}

pub fn ask_project(
    id: &str,
    assumption_id: &str,
    question: &str,
    eu_ai_act: bool,
    model: Option<&str>,
) -> Result<String, String> {
    let (_private, path) = snapshot_project(id)?;
    validate_id(assumption_id)?;
    if question.trim().is_empty() {
        return Err("Question must not be empty".into());
    }
    let model = model.filter(|m| !m.trim().is_empty()).unwrap_or("phi3:14b");
    if model.starts_with('-') || model.contains('\0') {
        return Err("Invalid model name".into());
    }
    let context = execute(&["workbench-context", &path.to_string_lossy(), assumption_id])?;
    let value: serde_json::Value =
        serde_json::from_str(&context).map_err(|e| format!("Invalid context JSON: {e}"))?;
    let mut temp = tempfile::Builder::new()
        .prefix("context-")
        .suffix(".json")
        .tempfile()
        .map_err(|e| e.to_string())?;
    serde_json::to_writer(&mut temp, &value).map_err(|e| e.to_string())?;
    temp.flush().map_err(|e| e.to_string())?;
    let mut args = vec![
        "ask",
        temp.path().to_str().ok_or("Invalid context path")?,
        "--provider",
        "ollama",
        "--model",
        model,
    ];
    if eu_ai_act {
        args.push("--eu-ai-act");
    }
    args.extend(["--", question]);
    let output = execute(&args)?;
    serde_json::from_str::<serde_json::Value>(&output)
        .map_err(|e| format!("Invalid ask JSON: {e}"))?;
    Ok(output)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;

    #[test]
    fn interpreter_paths_follow_platform_conventions() {
        let root = Path::new("checkout");
        assert_eq!(venv_python_for(root, true), root.join(".venv/Scripts/python.exe"));
        assert_eq!(venv_python_for(root, false), root.join(".venv/bin/python"));
        assert_eq!(fallback_python_for(true), "python");
        assert_eq!(fallback_python_for(false), "python3");
    }

    #[test]
    fn projects_live_under_local_os_data_directory() {
        let base = Path::new("base-data");
        assert_eq!(project_dir_under(base), base.join("scenario-workbench/projects"));
    }

    #[test]
    fn creates_missing_local_data_anchor_before_app_directories() {
        let root = tempfile::tempdir().unwrap();
        let projects = root.path().join("new-data/scenario-workbench/projects");
        let dir = open_directory(&projects, true).unwrap();
        assert!(dir.dir_metadata().unwrap().is_dir());
        assert!(projects.is_dir());
    }

    #[cfg(unix)]
    #[test]
    fn new_app_directories_are_private() {
        use std::os::unix::fs::PermissionsExt;
        let root = tempfile::tempdir().unwrap();
        let projects = root.path().join("scenario-workbench/projects");
        open_directory(&projects, true).unwrap();
        for path in [projects.parent().unwrap(), projects.as_path()] {
            assert_eq!(fs::metadata(path).unwrap().permissions().mode() & 0o777, 0o700);
        }
    }

    #[cfg(unix)]
    #[test]
    fn fifo_project_is_rejected_without_blocking() {
        use std::ffi::CString;
        use std::time::Duration;
        let root = tempfile::tempdir().unwrap();
        let path = root.path().join("blocked.toml");
        let c_path = CString::new(path.as_os_str().as_encoded_bytes()).unwrap();
        assert_eq!(unsafe { libc::mkfifo(c_path.as_ptr(), 0o600) }, 0);
        let directory = open_directory(root.path(), false).unwrap();
        let (sender, receiver) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let _ = sender.send(open_regular(&directory, "blocked.toml").is_err());
        });
        assert_eq!(receiver.recv_timeout(Duration::from_millis(500)).unwrap(), true);
    }

    #[cfg(unix)]
    #[test]
    fn intermediate_app_directory_symlink_is_rejected() {
        let root = tempfile::tempdir().unwrap();
        let outside = tempfile::tempdir().unwrap();
        fs::create_dir(outside.path().join("projects")).unwrap();
        std::os::unix::fs::symlink(outside.path(), root.path().join("scenario-workbench")).unwrap();
        assert!(open_directory(&root.path().join("scenario-workbench/projects"), true).is_err());
    }

    #[cfg(windows)]
    #[test]
    fn junction_or_symlinked_project_directory_is_rejected() {
        let root = tempfile::tempdir().unwrap();
        let outside = tempfile::tempdir().unwrap();
        let link = root.path().join("projects");
        // Symlink creation may require developer mode; junctions should still be checked.
        if std::os::windows::fs::symlink_dir(outside.path(), &link).is_ok() {
            assert!(open_directory(&link, false).is_err());
        }
    }

    #[cfg(unix)]
    #[test]
    fn listing_rejects_symlinked_project_directory() {
        let root = tempfile::tempdir().unwrap();
        let outside = tempfile::tempdir().unwrap();
        std::fs::write(
            outside.path().join("secret.toml"),
            "[project]\nreview_status = 'approved'\n",
        )
        .unwrap();
        let linked = root.path().join("projects");
        std::os::unix::fs::symlink(outside.path(), &linked).unwrap();
        assert!(list_projects_in(&linked).is_err());
    }

    #[cfg(unix)]
    #[test]
    fn project_handle_survives_file_swap_without_reading_symlink_target() {
        let root = tempfile::tempdir().unwrap();
        let outside = tempfile::tempdir().unwrap();
        let project = root.path().join("draft.toml");
        fs::write(&project, "safe").unwrap();
        let mut opened = project_file_in(root.path(), "draft").unwrap();
        let secret = outside.path().join("secret.toml");
        fs::write(&secret, "secret").unwrap();
        fs::remove_file(&project).unwrap();
        std::os::unix::fs::symlink(&secret, &project).unwrap();
        assert!(project_file_in(root.path(), "draft").is_err());
        let mut content = String::new();
        opened.read_to_string(&mut content).unwrap();
        assert_eq!(content, "safe");
    }

    #[test]
    fn invalid_toml_draft_remains_listed_and_editable() {
        let dir = tempfile::tempdir().unwrap();
        std::fs::write(dir.path().join("unfinished.toml"), "[project\n").unwrap();
        let projects = list_projects_in(dir.path()).unwrap();
        assert_eq!(projects.len(), 1);
        assert_eq!(projects[0].id, "unfinished");
        assert_eq!(projects[0].review_status, "invalid");
    }

    #[test]
    fn project_ids_reject_traversal_and_separators() {
        for id in [
            "../escape",
            "a/b",
            "a\\b",
            ".",
            "..",
            "",
            "a.toml",
            " a",
            "a\n",
        ] {
            assert!(validate_id(id).is_err(), "accepted {id:?}");
        }
        assert!(validate_id("project-1_2").is_ok());
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn atomic_replace_stays_in_open_directory_after_parent_swap() {
        let root = tempfile::tempdir().unwrap();
        let outside = tempfile::tempdir().unwrap();
        let projects = root.path().join("projects");
        let held = root.path().join("held");
        fs::create_dir(&projects).unwrap();
        fs::write(projects.join("project.toml"), "original").unwrap();
        fs::write(outside.path().join("project.toml"), "secret").unwrap();
        atomic_replace_with(&projects.join("project.toml"), |file| {
            file.write_all(b"replacement")?;
            fs::rename(&projects, &held)?;
            std::os::unix::fs::symlink(outside.path(), &projects)?;
            Ok(())
        })
        .unwrap();
        assert_eq!(
            fs::read_to_string(outside.path().join("project.toml")).unwrap(),
            "secret"
        );
        assert_eq!(
            fs::read_to_string(held.join("project.toml")).unwrap(),
            "replacement"
        );
    }

    #[test]
    fn atomic_replace_preserves_existing_file_on_staging_failure() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("project.toml");
        std::fs::write(&path, "original").unwrap();
        let result = atomic_replace_with(&path, |file| {
            file.write_all(b"partial")?;
            Err(std::io::Error::other("interrupted write"))
        });
        assert!(result.is_err());
        assert_eq!(std::fs::read_to_string(path).unwrap(), "original");
    }

    #[test]
    fn atomic_replace_publishes_complete_content_and_removes_staging_file() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("project.toml");
        std::fs::write(&path, "original").unwrap();
        atomic_replace_with(&path, |file| file.write_all(b"replacement")).unwrap();
        assert_eq!(std::fs::read_to_string(&path).unwrap(), "replacement");
        assert_eq!(std::fs::read_dir(dir.path()).unwrap().count(), 1);
    }

    #[test]
    fn exclusive_persistence_does_not_replace_an_existing_project() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("project.toml");
        std::fs::write(&path, "original").unwrap();
        let directory = open_directory(dir.path(), false).unwrap();
        assert!(publish_with(&directory, "project.toml", false, |file| file.write_all(b"new")).is_err());
        assert_eq!(std::fs::read_to_string(path).unwrap(), "original");
        assert_eq!(std::fs::read_dir(dir.path()).unwrap().count(), 1);
    }

    #[test]
    fn project_workflow_uses_data_directory_and_never_overwrites_on_create() {
        let dir = tempfile::tempdir().unwrap();
        let old = std::env::var_os("XDG_DATA_HOME");
        // This is the only test using XDG_DATA_HOME; other tests use explicit paths.
        unsafe { std::env::set_var("XDG_DATA_HOME", dir.path()) };
        let result = (|| {
            let project = create_project("local_project")?;
            assert!(project.content.contains("project_id = \"local_project\""));
            assert!(project.content.contains("state_id = \"local_project-v1\""));
            assert_eq!(list_projects()?[0].review_status, "draft");
            assert_eq!(load_project("local_project")?.content, project.content);
            #[cfg(unix)]
            {
                let projects = dir.path().join("scenario-workbench/projects");
                let held = dir.path().join("held-projects");
                std::fs::rename(&projects, &held).unwrap();
                std::os::unix::fs::symlink(&held, &projects).unwrap();
                assert!(
                    load_project("local_project").is_err(),
                    "project directory symlink was followed"
                );
                assert!(
                    create_project("another_project").is_err(),
                    "create followed project directory symlink"
                );
                std::fs::remove_file(&projects).unwrap();
                std::fs::rename(&held, &projects).unwrap();
            }
            assert!(create_project("local_project").is_err());
            assert_eq!(load_project("local_project")?.content, project.content);
            let edited = project
                .content
                .replace("review_status = \"draft\"", "review_status = \"approved\"");
            save_project("local_project", &edited)?;
            assert_eq!(load_project("local_project")?.content, edited);
            assert!(validate_project("local_project")?.contains("Valid reviewed project"));
            #[cfg(unix)]
            {
                let output_dir = dir.path().join("scenario-workbench/projects/outputs");
                std::os::unix::fs::symlink("/proc", &output_dir).unwrap();
                run_analysis("local_project", "example_assumption", "report")?;
                fs::remove_file(output_dir).unwrap();
            }
            assert!(
                run_analysis("local_project", "example_assumption", "report")?.contains("<html")
            );
            assert!(
                run_analysis("local_project", "example_assumption", "compare")?.contains("<html")
            );
            Ok::<_, String>(())
        })();
        unsafe {
            match old {
                Some(value) => std::env::set_var("XDG_DATA_HOME", value),
                None => std::env::remove_var("XDG_DATA_HOME"),
            }
        }
        result.unwrap();
    }
}
