# 08 · Intake and handoff

Status: UPDATED WORKING COPY v0.3; source-backed facts retained; conversational wording adapted from Keith’s supplied transcripts. Not a new claim of company approval.

## CARD intake-001 · First question, always
Triggers: any deal discussion, "I have a property", "my client needs funding", inbound investor
Say: "Is this strictly an investment property, or will the borrower or a family member live there?"
If owner-occupied, personal use, a family member will live there, or unclear: show `esc-occupancy` and stop program discussion.

## CARD intake-001b · Alternate wording (Recruiter Operations Manual §14)
Say: "Is this for investment purposes, or will it be someone’s primary residence?"
Rule: if it is a primary residence, do not present the 3:1:3 compensation program.

## CARD intake-borrower-positioning
Source: Recruiter Operations Manual v1.1, §12
Triggers: a borrower asks a question about their own loan
Say: "Tell me what you’re trying to do, and I’ll get you connected with our financing team."
Questions about terms, approval, underwriting, closing, title, appraisal or conditions go to an authorized InterCapital representative (`esc-keith`).
Never say to a borrower: "You are approved." "We will fund this." "Your rate will be..." "Your LTV will be..." "The loan will close." "You do not need documentation." "You qualify."

## CARD intake-002 · Facts to route an opportunity
Say: "What’s the property, what are you trying to do, and when do you need the funding?"
Gather only what is needed for routing (mark anything unknown as unknown):
1. Investor name and entity (LLC) name
2. Referring agent and brokerage
3. Property address and type
4. Occupancy and business purpose
5. Transaction type: purchase, rehab, refinance, construction, bridge
6. Purchase price or payoff
7. Rehab or construction budget
8. Estimated value or after-repair value
9. Requested amount and use of funds
10. Contract status and timeline
11. Investor experience
12. Exit strategy: sell, rent, refinance
13. Known issues
Detailed financial qualification belongs with the financing team.

## CARD intake-safe-channel
Triggers: client reads out a Social Security number, bank account, card number, "I'll email you my bank statements", "can I text you my documents"
Say: "Please don’t send those details here. Let me get you the correct secure submission link."
Watch: never write sensitive numbers in HubSpot notes.

## CARD intake-application (DRAFT: NEEDS APPROVAL)
Triggers: how do I apply, where's the application, I'm ready, send me the link
Say: "I’ll get you the correct application link. Our financing team will review it and explain the next step."
After the call: send the verified application link from the currently active platform (personalized link for partner referrals). Log it in HubSpot.
Source: Darryl, December 4, 2026: the main goal of an inbound conversation is getting the client to complete the application.

## CARD intake-handoff · Warm handoff to the financing team
Say: "With [Investor Name]’s permission, I’m introducing them from [Agent/Brokerage]. They need [purpose] for [property], with a target of [date]; the known issue is [issue]. Please confirm receipt and the next step."
Rule: confirm the investor agreed to be introduced. A sent link alone is not a qualified referral.

## CARD intake-inbound (DRAFT: NEEDS APPROVAL)
Say: "Thanks for calling InterCapital Funding. This is [Caller Name]. Are you looking for financing, or calling about our referral program?"
For investors calling InterCapital directly.
Flow:
1. Greet and identify: "Thanks for calling InterCapital Funding, this is [Caller Name]. Are you an investor looking for financing, or an agent or broker?"
2. Ask `intake-001` (occupancy).
3. "What are you looking to do: buy, renovate, refinance, or build?" Match to `programs/`.
4. "Were you referred by an agent or broker?" Record the referral source exactly.
5. Answer category questions from the program card only. Any rate, terms or approval question: `esc-keith`.
6. Send the application link (`intake-application`) or book Keith (`esc-keith`).
7. Close: one action, one owner, one date.
Source: Darryl, December 4, 2026 call-center discussion. Needs his approval.

## CARD intake-not-fit-yet
Triggers: client has no property yet, just exploring, how much can I borrow
Say: "Tell me what you’re planning. I can connect you with our financing team to discuss the next step."

## CARD intake-sources
Source: Recruiter Operations Manual v1.1, §14 Step 1
Record where the lead came from: agent, broker, brokerage, wholesaler, contractor, investor group, property manager, direct borrower, or existing partner.

## CARD intake-docs (for the caller's awareness only)
Source: Recruiter Operations Manual v1.1, §15
Triggers: what documents will they need, what do I need to send
Say: "Our team will tell you exactly what’s needed for the file. Let me coordinate that introduction."
Full list the team may request: borrower name and contact, entity information, property address, purchase contract, scope of work, rehab budget, estimated ARV and valuation support, exit strategy, loan purpose, occupancy certification, title company, insurance, entity documents, borrower authorization forms, broker approval documents, partner agreement and onboarding documents.
Rule: the caller never says a file is complete or eligible. Authorized InterCapital personnel decide.

## CARD intake-cash-credit-collateral (DRAFT: NEEDS APPROVAL)
Source: Executive Brokerage Presentation (composed by Maxine), slide 5
Triggers: how do I know if my investor is a good fit, what should my agents look for
Say: "We look at the three Cs: cash, credit, and collateral. You don’t need all three—two strong ones may give our team a starting point to work with."

## Three-Cs internal interpretation
Source: Maxine’s current instruction reporting Keith’s requested presentation addition. Two of cash, credit and collateral may provide a starting point; it is not a universal product rule. Do not say “two Cs qualifies you.” Do not imply zero cash, poor credit, no property, or insufficient documentation is automatically acceptable. Exact standards are determined by the financing team. Keep ARV, as-is value and purchase cost distinct. Rental income is not by itself proof of qualification.
