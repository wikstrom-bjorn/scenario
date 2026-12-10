mod backend;

#[tauri::command]
async fn list_projects() -> Result<Vec<backend::ProjectSummary>, String> {
    tauri::async_runtime::spawn_blocking(backend::list_projects)
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn create_project(id: String) -> Result<backend::ProjectData, String> {
    tauri::async_runtime::spawn_blocking(move || backend::create_project(&id))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn load_project(id: String) -> Result<backend::ProjectData, String> {
    tauri::async_runtime::spawn_blocking(move || backend::load_project(&id))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn save_project(id: String, content: String) -> Result<backend::ProjectData, String> {
    tauri::async_runtime::spawn_blocking(move || backend::save_project(&id, &content))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn validate_project(id: String) -> Result<String, String> {
    tauri::async_runtime::spawn_blocking(move || backend::validate_project(&id))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn run_analysis(id: String, assumption_id: String, kind: String) -> Result<String, String> {
    tauri::async_runtime::spawn_blocking(move || backend::run_analysis(&id, &assumption_id, &kind))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn ask_project(
    id: String,
    assumption_id: String,
    question: String,
    eu_ai_act: bool,
    model: Option<String>,
) -> Result<String, String> {
    tauri::async_runtime::spawn_blocking(move || {
        backend::ask_project(&id, &assumption_id, &question, eu_ai_act, model.as_deref())
    })
    .await
    .map_err(|e| e.to_string())?
}

fn preferred_language(path: &std::path::Path, fallback_locale: &str) -> String {
    let configured = std::fs::read_to_string(path).ok();
    let locale = configured
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(fallback_locale);
    if locale.is_empty() {
        return String::new();
    }
    let code = locale
        .split(['-', '_', '.'])
        .next()
        .unwrap_or("en")
        .to_ascii_lowercase();
    if code.len() == 2 && code.bytes().all(|b| b.is_ascii_lowercase()) {
        code
    } else {
        "en".into()
    }
}

#[tauri::command]
async fn system_language() -> String {
    tauri::async_runtime::spawn_blocking(system_language_blocking)
        .await
        .unwrap_or_default()
}

fn system_language_blocking() -> String {
    #[cfg(not(target_os = "linux"))]
    {
        // WebView's navigator.language follows the host system on macOS and Windows.
        String::new()
    }
    #[cfg(target_os = "linux")]
    {
        let home = std::env::var_os("HOME")
            .map(std::path::PathBuf::from)
            .unwrap_or_default();
        let preference = home.join(".config/omarchy/language");
        let fallback = std::env::var("LC_MESSAGES")
            .ok()
            .filter(|s| !s.is_empty())
            .or_else(|| std::env::var("LANG").ok())
            .unwrap_or_default();
        preferred_language(&preference, &fallback)
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![
            list_projects,
            create_project,
            load_project,
            save_project,
            validate_project,
            run_analysis,
            ask_project,
            system_language
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

#[cfg(test)]
mod language_tests {
    use super::*;

    #[test]
    fn commands_return_futures_instead_of_blocking_results() {
        fn is_future<T: std::future::Future>(_: T) {}
        is_future(list_projects());
        is_future(create_project("demo".into()));
        is_future(load_project("demo".into()));
        is_future(save_project("demo".into(), "text".into()));
        is_future(validate_project("demo".into()));
        is_future(run_analysis(
            "demo".into(),
            "assumption".into(),
            "report".into(),
        ));
        is_future(ask_project(
            "demo".into(),
            "assumption".into(),
            "?".into(),
            false,
            None,
        ));
        is_future(system_language());
    }

    #[test]
    fn omarchy_language_overrides_process_locale() {
        let dir = tempfile::tempdir().unwrap();
        let preference = dir.path().join("language");
        std::fs::write(&preference, "sv\n").unwrap();
        assert_eq!(preferred_language(&preference, "en_US.UTF-8"), "sv");
    }

    #[test]
    fn missing_system_locale_defers_to_webview_language() {
        let dir = tempfile::tempdir().unwrap();
        assert_eq!(preferred_language(&dir.path().join("missing"), ""), "");
    }

    #[test]
    fn process_locale_falls_back_when_omarchy_preference_missing() {
        let dir = tempfile::tempdir().unwrap();
        assert_eq!(
            preferred_language(&dir.path().join("missing"), "en_US.UTF-8"),
            "en"
        );
    }
}
