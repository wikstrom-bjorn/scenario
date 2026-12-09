# Jämförelse: Scenario kontra vanlig modellgranskning – issue #1124

Underlag: `evidence.md` + `runtime-probe.json` för båda de senare genomgångarna. Scenario-grenen fick därutöver vårt **egenförfattade, ogranskade** `project-draft.toml` och den faktiska Scenario-kärnans `trace.json`. Det är alltså en kvalitativ jämförelse med olika analystid, inte ett blindat försök med sakkunnig bedömning. En första modellgranskning med endast `evidence.md` ligger i `baseline.md`.

## Resultat mot rubriken i RUBRIC.md

- Båda skiljer mellan synligt obesvarade och dolda frågor, beskriver varför `getPlainData(includeEmpty:false)` inte räcker, hittar dolda frågor med kvarvarande svar, uppmärksammar synlighet på sidnivå, ger `impact26 → impact27`-steg, håller poängpåverkan som oprövad och föreslår testbara åtgärder.
- Den vanliga genomgången med samma kördata (`baseline-enriched.md`) är **mer omedelbart användbar för en maintainer**: den specificerar förväntat beteende för flera namngivna frågor i design- och implementationsgrenarna och tar upp import, två språkexporter, policy för obligatoriska fritextfält och växling tillbaka till en synlig gren.
- Scenario-grenen (`scenario-assisted.md`) ger tydligare spårning från tre antaganden till tänkbara effekter, men det är vårt eget grafbygge; kärnan visar strukturell räckvidd och ett ifrågasatt antagande, inte att effekten inträffar. De viktigaste nytillkomna iakttagelserna kom från en **separat SurveyJS-körning**, inte från Scenario självt.
- Redan den första blinda genomgången (`baseline.md`), utan runtimeproben, föreslog test av ett gammalt svar som blir dolt. Scenario kan alltså inte tillskrivas upptäckten av detta gränsfall i detta försök.

**Slutsats:** Inget stöd här för att Scenario ger bättre extern återkoppling än en vanlig modell med samma underlag. Det kan ge bättre dokumentation av *hur* feedbacken har byggts och vilka antaganden som ifrågasatts, men värdet behöver testas på fler ärenden och bedömas av en relevant människa. Publicera inte ett påstående om överlägsenhet. Efter test och granskning skickades en avgränsad kommentar till [issue #1124](https://github.com/canada-ca/aia-eia-js/issues/1124#issuecomment-7554029441).

**Verifierat i den första fasen:** `survey-vue@1.7.23`-modellen behåller ett dolt `impact27`-svar i `getPlainData`; frågans synlighetsflagga kan vara sann när dess sida är dold. **Ursprungligen oprövat:** slutligt UI-resultat, exportens faktiska innehåll, faktisk ändring av påverknivå, maintainer-nytta.

## Uppdatering efter webbgränssnittstest

`ui-test.md` dokumenterar en lokal, framgångsrik produktionsbyggnad och två verkliga browserflöden. Synligt obesvarade `impact27` saknas på resultatsidan utan varning (#1124). Ett dolt, tidigare besvarat `impact27` håller kvar löpande poäng 1 i formuläret men efter Complete visas poäng 0 och svaret saknas i slutresultatet; detta överensstämmer med det redan öppna problemet #1143. Den tidigare hypotesen om att ett dolt gammalt svar skulle synas i **slutresultatet** är därmed motbevisad för testflödet. PDF-filer har inte genererats och importerad JSON har inte testats. Denna uppföljning förbättrar båda granskningsgrenarnas faktaunderlag; den ändrar inte slutsatsen om att Scenario inte visats ge bättre feedback än vanlig granskning.