# OUTREACH TRACKER — Google Sheets Template

## Instructions
1. Copy this into a Google Sheet
2. Add columns: Status (Sent/Responded/Confirmed/Completed), Date Sent, Response Date, Interview Date
3. Use Conditional Formatting: Responded = Yellow, Confirmed = Green, Completed = Blue
4. Add filter to Status column to track pipeline

---

## SEGMENT 1: STARTUPS

| # | Name | Company | Title | LinkedIn | Email Guess | Status | Notes |
|----|------|---------|-------|----------|------------|--------|-------|
| 1 | Anton Osika | Lovable | CEO | linkedin.com/in/antono | anton.osika@lovable.ai | - | Series B, $6.6B val |
| 2 | Robert Falck | Einride | CEO | linkedin.com/in/rfalck | robert@einride.com | - | PIPE $113M, Feb 2026 |
| 3 | Daniel Ek / Successor | Neko Health | CEO / CTO | (search) | (search) | - | Well-funded health AI |
| 4 | Jim Dowling | Hopsworks | CEO | linkedin.com/in/dowling | jim@hopsworks.ai | - | MLOps/feature store |
| 5 | Göran Sandahl | Opper | Co-founder | linkedin.com/in/gsandahl | goran@opper.ai | - | Pre-seed 2025 |
| 6 | (Unknown) | Unify | Founder | (search "Unify AI") | (search) | - | LLM orchestration |
| 7 | Lukas Saari | Tandem Health | Co-founder | linkedin.com/in/lsaari | lukas@tandemhealth.se | - | Healthcare SaaS |
| 8-15 | (Generic Startup PMs) | AI Companies | Product Manager | (search LinkedIn) | (search) | - | Filter: Stockholm, 500-5k connections |

---

## SEGMENT 2: CONSULTING

| # | Name | Company | Title | LinkedIn | Email Guess | Status | Notes |
|----|------|---------|-------|----------|------------|--------|-------|
| 16 | (Search: PwC Digital) | PwC Sweden | Director/Partner | linkedin.com/company/pwc | firstname.lastname@pwc.se | - | Governance + risk |
| 17 | (Search: EY Risk Lead) | EY Nordics | Senior Consultant | linkedin.com/company/ey | firstname.lastname@ey.com | - | Digital risk transform |
| 18 | (Search: KPMG Governance) | KPMG Sweden | Manager | linkedin.com/company/kpmg | firstname.lastname@kpmg.se | - | IT governance |
| 19 | (Search: Accenture Delivery) | Accenture | Delivery Lead | linkedin.com/company/accenture | firstname.lastname@accenture.com | - | Enterprise transform |
| 20 | (Search: Sogeti Change) | Sogeti Sweden | Engagement Manager | linkedin.com/company/sogeti | firstname.lastname@capgemini.com | - | Release/DevOps |
| 21 | (Search: Regent AI) | Regent | Partner/Senior Consultant | linkedin.com/company/regent | firstname.lastname@regent.se | - | CTO/CDO advisory |
| 22-30 | (Generic Consultants) | Various | Management Consultant | (search LinkedIn) | (search) | - | Filter: Stockholm, strategy, 10+ yrs |

---

## SEGMENT 3: PUBLIC SECTOR

| # | Name | Company | Title | LinkedIn | Email Guess | Status | Notes |
|----|------|---------|-------|----------|------------|--------|-------|
| 31 | (Search: Team Sweden AI) | Regeringskansliet | AI Coordinator | (government.se) | (search) | - | National AI strategy |
| 32 | (Search: DIGG Lead) | DIGG | Digital Strategist | linkedin.com/company/digg | (search) | - | Government digital |
| 33 | (Search: MSB Security) | MSB | Security Strategist | linkedin.com/company/msb | (search) | - | Cybersecurity/risk |
| 34 | (Search: Skatteverket CIO) | Skatteverket | CIO / Digital Lead | linkedin.com/company/skatteverket | (search) | - | Tax agency systems |
| 35 | (Search: Arbetsförmedlingen) | Arbetsförmedlingen | Product/Digital Lead | linkedin.com/company/arbetsformedlingen | (search) | - | Employment services |
| 36-45 | (Regional Government) | Region Stockholm / Västra Götaland | Digital Lead | (search LinkedIn) | (search) | - | Filter: region, digital |
| 46-50 | (Municipal) | Stockholm/Gothenburg Kommun | IT Strategist | (search LinkedIn) | (search) | - | Filter: kommun, digital |

---

## SEGMENT 4: ENTERPRISE (CTO/CDO)

| # | Name | Company | Title | LinkedIn | Email Guess | Status | Notes |
|----|------|---------|-------|----------|------------|--------|-------|
| 51 | (Search: Volvo Autonomous) | Volvo Group | CTO / Strategy | linkedin.com/company/volvo-group | (search) | - | Automotive AI |
| 52 | (Search: Polestar Digital) | Polestar | CTO / Digital | linkedin.com/company/polestar | (search) | - | EV + connected car |
| 53 | (Search: SEB Transformation) | SEB | Transformation Lead | linkedin.com/company/seb | (search) | - | Finance + digital |
| 54 | (Search: Klarna AI) | Klarna | VP Product / AI Lead | linkedin.com/company/klarna | (search) | - | FinTech unicorn |
| 55 | (Search: Spotify ML) | Spotify | ML Lead / Algorithm | linkedin.com/company/spotify | (search) | - | Recommendation engine |
| 56-60 | (Other Enterprise) | (Various) | CTO / CDO | (search LinkedIn) | (search) | - | Filter: Volvo, SEB, Klarna, Telenor, Telia, H&M |

---

## TRACKER COLUMNS TO ADD

Add these columns to your Google Sheet (after Email Guess):

- **Date Sent** — When message was sent (auto-fill with TODAY())
- **Response Date** — When they replied (if applicable)
- **Response Time** — Days to respond
- **Status** — Sent / Responded / Confirmed / Completed / No Response
- **Interview Date** — When scheduled
- **Interview Complete?** — Yes/No
- **Key Insight** — 1-2 key quotes from interview
- **Fit Score** — 1-5 (how good a pilot fit this person/company is)
- **Follow-up Notes** — Next action

---

## SAMPLE FILLED ROW

| # | Name | Company | Title | Status | Date Sent | Response Date | Interview Date | Key Insight | Fit Score |
|----|------|---------|-------|--------|-----------|---|---|---|---|
| 1 | Anton Osika | Lovable | CEO | Completed | 2026-12-09 | 2026-12-09 | 2026-12-13 | "We model feature cascades with dependency matrix" | 5 |

---

## TRACKER FORMULAS (Optional)

### Count Responses by Segment
```
=COUNTIF(A:A,"Responded")
=COUNTIF(A:A,"Confirmed")
=COUNTIF(A:A,"Completed")
```

### Response Rate %
```
=COUNTIF(D:D,"Responded")/COUNTIF(D:D,"Sent")*100
```

### Interview Confirmation Rate
```
=COUNTIF(D:D,"Confirmed")/COUNTIF(D:D,"Responded")*100
```

---

## NEXT STEPS

1. **Mon Dec 9:** 
   - Copy this sheet to Google Drive
   - Add your 50 candidates
   - Set up Calendly

2. **Tue-Wed Dec 10-11:** 
   - Send Phase 1 (20 messages)
   - Track responses

3. **Thu-Fri Dec 12-13:** 
   - Send Phase 2 (20-25 messages)
   - Confirm interviews

4. **Mon-Fri Dec 15-20:** 
   - Conduct interviews
   - Record findings

---

**Success = 8+ interviews confirmed by Dec 15 ✅**
