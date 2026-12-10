import { invoke } from "@tauri-apps/api/core";

type ProjectSummary = { id: string; review_status: string };
type ProjectData = { id: string; content: string };
type AnalysisKind = "report" | "compare";
type Locale = "sv" | "en";

function localeFor(language: string): Locale {
  return language.toLowerCase().startsWith("sv") ? "sv" : "en";
}

const translations = {
  en: {
    title: "Scenario · Workbench", sidebarLabel: "Projects and navigation", brand: "WORKBENCH",
    projectsHeading: "PROJECTS", projectCountLabel: "Number of projects", projectListLabel: "Project list",
    loading: "Loading projects…", newProject: "New project", projectPlaceholder: "project-name",
    createProject: "Create project", uniqueId: "Use a unique project ID.", localWorkbench: "Local workbench",
    euMode: "· EU mode fetches an external source", workbenchHeading: "WORKBENCH",
    chooseProject: "Select a project", localAnalysis: "Local analysis",
    introEyebrow: "SCENARIO / ANALYSIS TOOL", introTitle: "From assumption to insight.",
    introDescription: "Review the project brief, test assumptions, and keep people in control of decisions.",
    briefEyebrow: "01 / BRIEF", projectDefinition: "Project definition", saved: "Saved",
    editorLabel: "Edit the project's TOML content",
    editorHelp: "Changes are not saved automatically. Save before validating or running an analysis.",
    saveChanges: "Save changes", humanReview: "Human review",
    reviewHelpStart: "Review every claim in the TOML file. Approval explicitly changes",
    reviewHelpEnd: "to", reviewHelpSave: "; then save.", reviewConfirm: "I have reviewed the brief",
    markReviewed: "Mark as reviewed", runEyebrow: "02 / RUN", analysisTitle: "Analysis",
    reviewDraft: "Draft", assumptionLabel: "Assumption to test", chooseAssumption: "Select an assumption",
    assumptionHelp: "IDs are read from", projectFileSuffix: "in the project file.",
    validate: "Validate", report: "Report", compare: "Compare",
    savedOnly: "Validation and analysis use only saved project content.",
    modelEyebrow: "03 / LOCAL MODEL", askModel: "Ask the model", modelName: "Model name (local)",
    modelPlaceholder: "e.g. phi3:14b", yourQuestion: "Your question",
    questionPlaceholder: "What happens if the assumption does not hold?",
    euPerspective: "Include EU AI Act perspective", askQuestion: "Ask question",
    modelDisclaimer: "Model responses are suggestions, not reviewed decisions.",
    resultsEyebrow: "04 / RESULTS", resultsTitle: "Results", noResult: "NO RESULT",
    outputPlaceholder: "Run validation, create a report, or ask a question to see results here.",
    reportFrameTitle: "Isolated analysis report preview", welcomeTitle: "Select a project to begin",
    welcomeDescription: "Open an existing project from the list or create a new one.",
    missingElement: "Missing interface element: {id}", unsaved: "Unsaved changes",
    reviewUnsaved: "Reviewed · unsaved", reviewApproved: "Reviewed",
    noProjects: "No projects yet. Create one below.", failed: "Action failed: {error}",
    selectProjectFirst: "Select a project first.", saveFirst: "There are unsaved changes. Save the project before continuing.",
    missingAssumption: "Select an assumption before continuing.", leaveUnsaved: "You have unsaved changes. Leave the project without saving?",
    opened: "Project {id} opened.", createUnsaved: "You have unsaved changes. Create a new project without saving?",
    missingId: "Enter a project ID.", createdListError: "Project created, but the list could not be loaded: {error}",
    created: "Project {id} created. Review the brief before analysis.",
    savedMessage: "Project saved. Run validation before analysis.",
    reviewMissing: 'Could not find review_status = "draft" in [project]. Edit the project definition manually.',
    reviewMarked: "Marked as reviewed in the editor. Save and validate to apply the change.",
    validationKind: "VALIDATION", validationDone: "Validation complete.",
    reportKind: "REPORT", compareKind: "COMPARISON", reportDone: "Report complete.", compareDone: "Comparison complete.",
    missingModel: "Enter a model name and question.", answerKind: "MODEL RESPONSE",
    answerDone: "Model response received. Review it critically.",
  },
  sv: {
    title: "Scenario · Arbetsyta", sidebarLabel: "Projekt och navigering", brand: "ARBETSYTA",
    projectsHeading: "PROJEKT", projectCountLabel: "Antal projekt", projectListLabel: "Projektlista",
    loading: "Hämtar projekt …", newProject: "Nytt projekt", projectPlaceholder: "projektnamn",
    createProject: "Skapa projekt", uniqueId: "Använd ett unikt projekt-ID.", localWorkbench: "Lokal arbetsyta",
    euMode: "· EU-läge hämtar extern källa", workbenchHeading: "ARBETSYTA",
    chooseProject: "Välj ett projekt", localAnalysis: "Lokal analys",
    introEyebrow: "SCENARIO / ANALYSVERKTYG", introTitle: "Från antagande till insikt.",
    introDescription: "Granska projektunderlaget, pröva antaganden och behåll människan i beslutet.",
    briefEyebrow: "01 / UNDERLAG", projectDefinition: "Projektdefinition", saved: "Sparad",
    editorLabel: "Redigera projektets TOML-innehåll",
    editorHelp: "Ändringar sparas inte automatiskt. Spara innan du validerar eller analyserar.",
    saveChanges: "Spara ändringar", humanReview: "Mänsklig granskning",
    reviewHelpStart: "Granska varje påstående i TOML-filen. Godkännande ändrar uttryckligen",
    reviewHelpEnd: "till", reviewHelpSave: "; spara sedan.", reviewConfirm: "Jag har granskat underlaget",
    markReviewed: "Markera som granskat", runEyebrow: "02 / KÖRNING", analysisTitle: "Analys",
    reviewDraft: "Utkast", assumptionLabel: "Antagande att pröva", chooseAssumption: "Välj ett antagande",
    assumptionHelp: "ID:n läses från", projectFileSuffix: "i projektfilen.",
    validate: "Validera", report: "Rapport", compare: "Jämför",
    savedOnly: "Validering och analys använder endast sparat projektinnehåll.",
    modelEyebrow: "03 / LOKAL MODELL", askModel: "Fråga modellen", modelName: "Modellnamn (lokal)",
    modelPlaceholder: "t.ex. phi3:14b", yourQuestion: "Din fråga",
    questionPlaceholder: "Vad händer om antagandet inte håller?",
    euPerspective: "Inkludera EU AI Act-perspektiv", askQuestion: "Ställ fråga",
    modelDisclaimer: "Modellsvar är förslag, inte granskade beslut.",
    resultsEyebrow: "04 / RESULTAT", resultsTitle: "Resultat", noResult: "INGET RESULTAT",
    outputPlaceholder: "Kör en validering, skapa en rapport eller ställ en fråga för att se resultat här.",
    reportFrameTitle: "Isolerad förhandsvisning av analysrapport", welcomeTitle: "Välj ett projekt för att börja",
    welcomeDescription: "Öppna ett befintligt projekt i listan eller skapa ett nytt.",
    missingElement: "Saknat gränssnittselement: {id}", unsaved: "Osparade ändringar",
    reviewUnsaved: "Granskat · osparat", reviewApproved: "Granskat",
    noProjects: "Inga projekt ännu. Skapa ett nedan.", failed: "Åtgärden misslyckades: {error}",
    selectProjectFirst: "Välj ett projekt först.", saveFirst: "Det finns osparade ändringar. Spara projektet innan du fortsätter.",
    missingAssumption: "Välj ett antagande innan du fortsätter.", leaveUnsaved: "Du har osparade ändringar. Vill du lämna projektet utan att spara?",
    opened: "Projektet {id} har öppnats.", createUnsaved: "Du har osparade ändringar. Vill du skapa ett nytt projekt utan att spara?",
    missingId: "Ange ett projekt-ID.", createdListError: "Projektet skapades, men listan kunde inte hämtas: {error}",
    created: "Projektet {id} har skapats. Granska underlaget innan analys.",
    savedMessage: "Projektet har sparats. Kör validering före analys.",
    reviewMissing: 'Hittar inte review_status = "draft" i [project]. Ändra projektdefinitionen manuellt.',
    reviewMarked: "Markerat som granskat i redigeraren. Spara och validera för att tillämpa ändringen.",
    validationKind: "VALIDERING", validationDone: "Valideringen är klar.",
    reportKind: "RAPPORT", compareKind: "JÄMFÖRELSE", reportDone: "Rapporten är klar.", compareDone: "Jämförelsen är klar.",
    missingModel: "Ange modellnamn och fråga.", answerKind: "MODELLSVAR",
    answerDone: "Modellens svar har hämtats. Granska det kritiskt.",
  },
} as const;

type TranslationKey = keyof typeof translations.en;
async function resolveLocale(readSystemLanguage: () => Promise<string>, fallbackLanguage: string): Promise<Locale> {
  try {
    const language = await readSystemLanguage();
    return localeFor(language?.trim() || fallbackLanguage);
  }
  catch { return localeFor(fallbackLanguage); }
}
let locale: Locale = localeFor(navigator.language ?? "");
function t(key: TranslationKey, values: Record<string, string> = {}): string {
  return (translations[locale][key] as string).replace(/\{(\w+)\}/g, (match, name: string) => values[name] ?? match);
}
function localizeDocument(): void {
  document.documentElement.lang = locale;
  document.title = t("title");
  for (const [selector, attribute] of [
    ["[data-i18n]", "textContent"], ["[data-i18n-aria-label]", "aria-label"],
    ["[data-i18n-placeholder]", "placeholder"], ["[data-i18n-title]", "title"],
  ] as const) {
    for (const node of document.querySelectorAll<HTMLElement>(selector)) {
      const key = node.getAttribute(attribute === "textContent" ? "data-i18n" : `data-i18n-${attribute}`) as TranslationKey;
      if (attribute === "textContent") {
        if (node.id === "top-project" && active) continue;
        node.textContent = t(key);
      }
      else node.setAttribute(attribute, t(key));
    }
  }
}
const element = <T extends HTMLElement>(id: string): T => {
  const found = document.getElementById(id);
  if (!found) throw new Error(t("missingElement", { id }));
  return found as T;
};

const editor = element<HTMLTextAreaElement>("editor");
const assumption = element<HTMLSelectElement>("assumption");
const notice = element<HTMLElement>("notice");
const frame = element<HTMLIFrameElement>("report-frame");
const textOutput = element<HTMLElement>("text-output");
const placeholder = element<HTMLElement>("output-placeholder");
const reviewConfirm = element<HTMLInputElement>("review-confirm");
let projects: ProjectSummary[] = [];
let active: ProjectData | null = null;
let savedContent = "";
let working = false;
let lastNotice: { key: TranslationKey; values: Record<string, string> } | null = null;
let outputKind: TranslationKey = "noResult";

let localeRequest = 0;
async function refreshLocale(): Promise<void> {
  const request = ++localeRequest;
  const selected = await resolveLocale(() => invoke<string>("system_language"), navigator.language ?? "");
  if (request !== localeRequest) return;
  if (locale !== selected || document.body.style.visibility === "hidden") {
    locale = selected;
    localizeDocument();
    updateControls(); updateAssumptions(); renderProjects();
    element<HTMLElement>("output-kind").textContent = t(outputKind);
    if (lastNotice && !notice.hidden) notice.textContent = t(lastNotice.key, lastNotice.values);
  }
  document.body.style.visibility = "visible";
}

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function message(key: TranslationKey, isError = false, values: Record<string, string> = {}): void {
  lastNotice = { key, values };
  notice.textContent = t(key, values);
  notice.hidden = false;
  notice.classList.toggle("error", isError);
  notice.setAttribute("role", isError ? "alert" : "status");
}

function clearMessage(): void { notice.hidden = true; notice.textContent = ""; lastNotice = null; }
function dirty(): boolean { return active !== null && editor.value !== savedContent; }

function updateControls(): void {
  const hasProject = active !== null;
  const isDirty = dirty();
  const hasAssumption = assumption.value !== "";
  const approved = projectReviewStatus(editor.value) === "approved";
  element<HTMLElement>("save-state").textContent = t(isDirty ? "unsaved" : "saved");
  element<HTMLElement>("save-state").classList.toggle("unsaved", isDirty);
  element<HTMLElement>("review-badge").textContent = t(approved ? (isDirty ? "reviewUnsaved" : "reviewApproved") : "reviewDraft");
  element<HTMLElement>("review-badge").classList.toggle("approved", approved && !isDirty);
  // Project creation remains available even when no project is selected.
  element<HTMLFormElement>("create-form").querySelector("button")!.disabled = working;
  element<HTMLButtonElement>("save-button").disabled = working || !hasProject || !isDirty;
  element<HTMLButtonElement>("approve-button").disabled = working || !hasProject || !reviewConfirm.checked || approved;
  element<HTMLButtonElement>("validate-button").disabled = working || !hasProject || isDirty;
  for (const id of ["report-button", "compare-button", "ask-button"]) element<HTMLButtonElement>(id).disabled = working || !hasProject || isDirty || !hasAssumption;
  for (const control of document.querySelectorAll<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>("input, textarea, select")) {
    if (control.id !== "review-confirm") control.disabled = working;
  }
  reviewConfirm.disabled = working || !hasProject || approved;
  document.querySelectorAll<HTMLButtonElement>(".project-item").forEach(button => { button.disabled = working; });
}

function projectReviewStatus(content: string): string {
  const project = content.match(/^\s*\[project\]\s*$(?:\r?\n)([\s\S]*?)(?=^\s*\[|$(?![\s\S]))/m)?.[1] ?? "";
  return project.match(/^\s*review_status\s*=\s*["']([^"']+)["']/m)?.[1] ?? "draft";
}

function assumptionIds(content: string): string[] {
  const ids = new Set<string>();
  const blocks = content.split(/^\s*\[\[assumptions\]\]\s*$/m).slice(1);
  for (const block of blocks) {
    const local = block.split(/^\s*\[/m, 1)[0];
    const id = local.match(/^\s*id\s*=\s*["']([^"']+)["']/m)?.[1];
    if (id) ids.add(id);
  }
  return [...ids];
}

function updateAssumptions(): void {
  const previous = assumption.value;
  assumption.replaceChildren(new Option(t("chooseAssumption"), ""));
  for (const id of assumptionIds(editor.value)) assumption.add(new Option(id, id));
  assumption.value = [...assumption.options].some(option => option.value === previous) ? previous : "";
  updateControls();
}

function renderProjects(): void {
  const list = element<HTMLElement>("project-list");
  list.replaceChildren();
  element<HTMLElement>("project-count").textContent = String(projects.length);
  if (!projects.length) {
    const empty = document.createElement("p"); empty.className = "empty-list";
    empty.textContent = t("noProjects"); list.append(empty);
  }
  for (const project of projects) {
    const button = document.createElement("button");
    button.type = "button"; button.className = "project-item";
    button.classList.toggle("selected", active?.id === project.id);
    button.setAttribute("aria-current", active?.id === project.id ? "page" : "false");
    const glyph = document.createElement("span"); glyph.className = "project-glyph"; glyph.textContent = "▤";
    const name = document.createElement("span"); name.className = "project-name"; name.textContent = project.id;
    const dot = document.createElement("span"); dot.className = `status-dot ${project.review_status === "approved" ? "ok" : ""}`;
    dot.setAttribute("aria-label", t(project.review_status === "approved" ? "reviewApproved" : "reviewDraft"));
    button.append(glyph, name, dot);
    button.disabled = working;
    button.addEventListener("click", () => { void openProject(project.id); });
    list.append(button);
  }
}

async function run(task: () => Promise<void>): Promise<void> {
  if (working) return;
  working = true; clearMessage(); updateControls();
  try { await task(); }
  catch (error) { message("failed", true, { error: errorText(error) }); }
  finally { working = false; updateControls(); }
}

function requireSaved(): boolean {
  if (!active) { message("selectProjectFirst", true); return false; }
  if (dirty()) { message("saveFirst", true); editor.focus(); return false; }
  return true;
}

function requireAssumption(): boolean {
  if (assumption.value) return true;
  message("missingAssumption", true); assumption.focus(); return false;
}

function showText(text: string, kind: TranslationKey): void {
  frame.hidden = true; frame.removeAttribute("srcdoc");
  placeholder.hidden = true; textOutput.hidden = false;
  textOutput.textContent = text;
  outputKind = kind; element<HTMLElement>("output-kind").textContent = t(kind);
}

function showReport(html: string, kind: TranslationKey): void {
  textOutput.hidden = true; textOutput.textContent = ""; placeholder.hidden = true;
  // No scripts, navigation or network resources in the untrusted report preview.
  const csp = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'";
  frame.srcdoc = `<meta http-equiv="Content-Security-Policy" content="${csp}">` + html;
  frame.hidden = false;
  outputKind = kind; element<HTMLElement>("output-kind").textContent = t(kind);
}

function resetOutput(): void {
  frame.hidden = true; frame.removeAttribute("srcdoc"); textOutput.hidden = true; textOutput.textContent = "";
  placeholder.hidden = false; outputKind = "noResult"; element<HTMLElement>("output-kind").textContent = t(outputKind);
}

async function refreshProjects(): Promise<void> {
  projects = await invoke<ProjectSummary[]>("list_projects");
  renderProjects();
}

async function openProject(id: string): Promise<void> {
  if (working || active?.id === id) return;
  if (dirty() && !window.confirm(t("leaveUnsaved"))) return;
  await run(async () => {
    const data = await invoke<ProjectData>("load_project", { id });
    active = data; savedContent = data.content; editor.value = data.content;
    reviewConfirm.checked = false;
    element<HTMLElement>("work-area").hidden = false;
    element<HTMLElement>("welcome").hidden = true;
    element<HTMLElement>("top-project").textContent = data.id;
    element<HTMLElement>("file-name").textContent = `${data.id}.toml`;
    resetOutput(); updateAssumptions(); renderProjects();
    message("opened", false, { id: data.id });
  });
}

async function createProject(event: SubmitEvent): Promise<void> {
  event.preventDefault();
  if (working) return;
  if (dirty() && !window.confirm(t("createUnsaved"))) return;
  const input = element<HTMLInputElement>("new-id");
  const id = input.value.trim();
  if (!id) { message("missingId", true); input.focus(); return; }
  await run(async () => {
    const data = await invoke<ProjectData>("create_project", { id });
    active = data; savedContent = data.content; editor.value = data.content;
    input.value = ""; reviewConfirm.checked = false;
    element<HTMLElement>("work-area").hidden = false; element<HTMLElement>("welcome").hidden = true;
    element<HTMLElement>("top-project").textContent = data.id;
    element<HTMLElement>("file-name").textContent = `${data.id}.toml`;
    resetOutput(); updateAssumptions();
    // Do not discard the created project if refreshing the list fails.
    try { await refreshProjects(); }
    catch (error) { message("createdListError", true, { error: errorText(error) }); return; }
    message("created", false, { id: data.id });
  });
}

async function saveProject(): Promise<void> {
  if (!active || working || !dirty()) return;
  const id = active.id;
  const content = editor.value;
  await run(async () => {
    const data = await invoke<ProjectData>("save_project", { id, content });
    active = data; savedContent = data.content; editor.value = data.content;
    reviewConfirm.checked = false;
    updateAssumptions(); resetOutput();
    projects = projects.map(project => project.id === id ? { ...project, review_status: projectReviewStatus(data.content) } : project);
    renderProjects(); message("savedMessage");
  });
}

function approveReview(): void {
  if (working || !active || !reviewConfirm.checked) return;
  const section = editor.value.match(/(^\s*\[project\]\s*\r?\n)([\s\S]*?)(?=^\s*\[|$(?![\s\S]))/m);
  if (!section || !/^\s*review_status\s*=\s*["']draft["']/m.test(section[2])) {
    message("reviewMissing", true); return;
  }
  const changed = section[2].replace(/^(\s*review_status\s*=\s*)["']draft["']/m, '$1"approved"');
  editor.value = editor.value.slice(0, section.index!) + section[1] + changed + editor.value.slice(section.index! + section[0].length);
  reviewConfirm.checked = false; updateControls();
  message("reviewMarked");
}

async function validateProject(): Promise<void> {
  if (!requireSaved()) return;
  await run(async () => {
    const output = await invoke<string>("validate_project", { id: active!.id });
    showText(output, "validationKind"); message("validationDone");
  });
}

async function analysis(kind: AnalysisKind): Promise<void> {
  if (!requireSaved()) return;
  if (!requireAssumption()) return;
  await run(async () => {
    const html = await invoke<string>("run_analysis", { id: active!.id, assumptionId: assumption.value, kind });
    showReport(html, kind === "report" ? "reportKind" : "compareKind");
    message(kind === "report" ? "reportDone" : "compareDone");
  });
}

async function askProject(event: SubmitEvent): Promise<void> {
  event.preventDefault();
  if (!requireSaved()) return;
  if (!requireAssumption()) return;
  const question = element<HTMLTextAreaElement>("question").value.trim();
  const model = element<HTMLInputElement>("model").value.trim();
  if (!question || !model) { message("missingModel", true); return; }
  await run(async () => {
    const json = await invoke<string>("ask_project", { id: active!.id, assumptionId: assumption.value, question, euAiAct: element<HTMLInputElement>("eu-ai-act").checked, model });
    let display = json;
    try { display = JSON.stringify(JSON.parse(json), null, 2); } catch { /* Show raw response safely. */ }
    showText(display, "answerKind"); message("answerDone");
  });
}

editor.addEventListener("input", () => { resetOutput(); reviewConfirm.checked = false; updateAssumptions(); });
editor.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") { event.preventDefault(); void saveProject(); }
});
assumption.addEventListener("change", () => { resetOutput(); updateControls(); });
reviewConfirm.addEventListener("change", updateControls);
element<HTMLFormElement>("create-form").addEventListener("submit", event => { void createProject(event); });
element<HTMLButtonElement>("save-button").addEventListener("click", () => { void saveProject(); });
element<HTMLButtonElement>("approve-button").addEventListener("click", approveReview);
element<HTMLButtonElement>("validate-button").addEventListener("click", () => { void validateProject(); });
element<HTMLButtonElement>("report-button").addEventListener("click", () => { void analysis("report"); });
element<HTMLButtonElement>("compare-button").addEventListener("click", () => { void analysis("compare"); });
element<HTMLFormElement>("ask-form").addEventListener("submit", event => { void askProject(event); });
window.addEventListener("beforeunload", event => { if (dirty()) { event.preventDefault(); event.returnValue = ""; } });
window.addEventListener("focus", refreshLocale);
document.addEventListener("visibilitychange", () => { if (!document.hidden) void refreshLocale(); });
void refreshLocale().then(() => run(async () => { await refreshProjects(); if (projects.length) { // Load the first project after the list request has completed.
  const data = await invoke<ProjectData>("load_project", { id: projects[0].id });
  active = data; savedContent = data.content; editor.value = data.content;
  element<HTMLElement>("work-area").hidden = false; element<HTMLElement>("welcome").hidden = true;
  element<HTMLElement>("top-project").textContent = data.id; element<HTMLElement>("file-name").textContent = `${data.id}.toml`;
  updateAssumptions(); renderProjects();
} }));
