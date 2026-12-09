## Underbyggda observationer

- Resultatdatan skapas med `getPlainData({includeEmpty: false})`, och resultatsektionerna byggs enbart från denna data (`src/store.ts:307–330,354–455`). En obesvarad fråga får därför ingen egen post i den visade resultatlistan enligt den inspekterade koden.
- När `questionNames` är tom fylls den från `getAllQuestions()` filtrerat på poängsatta frågor. Poängberäkningen använder dessa namn, läser svar ur `survey.data`, behandlar `undefined` som 0 och lägger till frågans maxpoäng (`src/store.ts:61–79,147–207,307–330`). Utdragen visar ingen synlighetskontroll i denna kedja.
- Formuläret har både villkorligt synliga frågor och hela sidor: exempelvis `impact27` respektive sidorna för design/implementation (`src/survey-enfr.json:2997–3039` och angivna sidexempel).

## Hypoteser att pröva, inte fastslagna fel

- En synlig men obesvarad poängsatt fråga kan påverka beräkningen trots att den saknas i resultatlistan. Även en dold poängsatt fråga, exempelvis `impact27` när dess villkor inte uppfylls, kan ingå i samma nämnare/beräkning; om och hur det ändrar slutlig nivå kräver körning med konkreta svar.
- Enbart `answerData` räcker sannolikt inte för att avgöra om en saknad fråga var synlig när formuläret besvarades, särskilt efter filimport.

## Förslag till avgränsade tester och återkoppling

1. Välj ett svar som gör `impact27` synlig och lämna den tom; jämför med samma svar där `impact27` besvaras. Kontrollera resultatlistans markering, riskpoäng och nivå. Ändra därefter `impact26` så att `impact27` döljs och kontrollera att den **inte** markeras som obesvarad. Upprepa med projektfasernas villkorliga frågor och sidor.
2. Testa en synlig, obligatoriskt relevant men obesvarad fråga i en annars ifylld sektion samt en helt förbisedd synlig sektion. Båda bör gå att upptäcka i webbresultatet och i de två exportspråken utan jämförelse med en tom mall; dolda frågor ska inte räknas upp.
3. Importera samma delvis ifyllda datafil och jämför klassificering och poäng med ett formulär ifyllt direkt i gränssnittet (`Results.vue:408–416`). Kontrollera även att byte av styrande svar inte lämnar ett gammalt, numera dolt svar som falskt ”besvarat”.

**Implementeringsinriktning:** Härled listan över obesvarade från formulärets faktiska fråge-/sidsynlighet vid resultatgenerering, inte från alla namn som saknas i `answerData`. Håll presentation av saknade *synliga* svar skild från eventuell ändring av poängsättningen; verifiera den senare separat innan nivåregler ändras.