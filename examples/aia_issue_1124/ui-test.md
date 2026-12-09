# Webbgränssnittstest – canada-ca/aia-eia-js #1124 / #1143

Lokalt byggd `master` vid `b62573389db4946b4d70b7fa62c4ca8d9990dba3`, `npm ci --ignore-scripts`, `NODE_OPTIONS=--openssl-legacy-provider npm run build` (lyckades med befintliga lint/performance-varningar). Serverad lokalt på `/aia-eia-js/`, testad i en verklig Chromium-session. Inga verkliga personuppgifter matades in.

## Fall A – synligt obesvarad fråga (#1124)

1. Starta ny bedömning, välj designfas, lämna allt annat tomt, gå till sida 8.
2. Välj `impact26 = 0 to 25%` (`item1-0`). Följdfrågan `impact27` visas. Lämna den obesvarad.
3. Gå till sida 13 och klicka Complete.
4. **Observerat:** resultatets fråge-och-svarsektion visar endast `impact26`, inte `impact27`; ingen lista eller markör för obesvarade frågor finns. Resultatet visar Impact Level 1, Current Score 0 och Raw Impact Score 0. Denna nivå är INTE en validerad konsekvensnivå för ett på riktigt ofullständigt projekt, bara webbappens aktuella visning. Skärmbild: `results-missing-impact27.png`.

## Fall B – tidigare svar blir dolt (#1143, närliggande redan rapporterat fel)

1. Starta ny bedömning, designfas, sida 8. Välj `impact26 = 0 to 25%` och svara Yes (`item1-1`) på `impact27`. Det löpande fältet visar Current Score 1 och Raw Impact Score 1.
2. Ändra `impact26` till Unknown (`item6-0`). `impact27` försvinner från formuläret, men löpande poäng står **kvar på 1**. Skärmbild: `form-hidden-score-stale.png`.
3. Navigera till sida 13: poängen står fortfarande på 1. Klicka Complete.
4. **Observerat:** resultatsidan räknar om till Current Score 0 och Raw Impact Score 0. Resultatets fråga/svar visar `impact26=Unknown`, inte det tidigare `impact27`-svaret. De två DOM-sektioner som används som underlag för engelskt/franskt PDF-innehåll innehåller inte heller frågan. Skärmbild: `results-hidden-retained-impact27.png`.

**Skillnad mot tidigare modellprobe:** I `survey-vue@1.7.23`-modellen kan ett dolt `impact27`-svar finnas kvar i `getPlainData()` medan användaren fyller i formuläret. Vi hade tidigare en hypotes om att detta även skulle synas i slutresultatet. Webbläsartestet **motbevisade den hypotesen för detta flöde**: det visas inte efter Complete. Vi har inte kontrollerat PDF-filen efter generering eller import av sparad JSON. Påstå inte att slutresultatet exponerar det dolda svaret.

#1143 beskriver redan samma typ av löpande poängfel och korrekt omräkning på resultatsidan, men med en annan följdfråga. Återrapportera inte detta som ett nytt oberoende fynd; använd det som korsreferens.

## Begränsningar

Endast dessa två manuella flöden är testade. Ingen domänbedömning av kanadensisk konsekvensklassificering gjordes. Ingen faktisk PDF-fil laddades ned eller granskades. Den lokala byggens startsida gav ett konsolfel (`Cannot read properties of undefined (reading 'innerHTML')`) vid första sidladdningen, men formuläret fungerade därefter och de testade interaktionerna gav inga nya konsolfel; orsaken är inte utredd och ligger utanför detta test. Den avgränsade återkopplingen skickades senare till [issue #1124](https://github.com/canada-ca/aia-eia-js/issues/1124#issuecomment-7554029441).
