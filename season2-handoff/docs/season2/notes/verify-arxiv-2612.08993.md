# Fact-check: arXiv 2612.08993

Checked 2026-12-15 with curl against arxiv.org/abs/2612.08993, arxiv.org/html/2612.08993v1 (LaTeXML HTML, converted to text) and arxiv.org/pdf/2612.08993 (PDF downloaded, but no PDF text extractor was installed, so the HTML version was used for the text).

## Does the paper exist?

Yes. Identifier resolves (HTTP 200).

- Title: "When Not to Exploit: LLM Poker Agents with Hierarchical Opponent Memory and Confidence Gates"
- Authors (as shown on the abs page, which is truncated after three names): Kang Wang, Hongming Zhang, Yanna Wang, and others not captured.
- Submitted: 5 Dec 2026 (arXiv v1)
- Subjects: cs.AI. 9 pages, 3 figures, 4 tables.

## Abstract (from arxiv.org/abs/2612.08993)

"In poker, profit against non-balanced opponents comes from modeling the specific opponent instead of playing well in isolation. Large language models (LLMs) are natural candidates for such adaptation, but their opponent-modeling ability has not been measured systematically. We build a four-rung ladder of LLM poker agents (memory, memory plus a game-theory solver prior, exploitation gated by the LLM's own reads of the opponent, and deception against opponents that model the agent back), evaluated under a paired-deal protocol with all-in equity correction, against opponents spanning exploitable styles, an approximate solver, and adaptive LLMs. Three findings emerge. First, memory converts exploitable styles into significant profit, and an ablation attributes roughly half of that profit to the memory content itself rather than prompt scaffolding; against adaptive opponents, it adds nothing. Second, the LLM's reads of the opponent's current hand are trustworthy but its judgment of "when to exploit" is biased: the gated agent wins where opponents are exploitable, loses against balanced ones, and collapses at six-max tables, where single-opponent reads do not survive multiway pots. Third, an opponent's model of the agent is cheaply writable: randomizing bet sizes corrupts it at no measurable cost, and seeding a false persona before switching styles rewrites even a strong exploiter's profile, at a seeding cost that 200 hands do not repay."

## The three claims

**(1) Seeding a false persona rewrote a strong exploiter's model of the player. SUPPORTED.**
Section 5.7, "Active image seeding". The paper says: "Seeding a persona measurably rewrites the opponent's model at both the narrative and the statistical layer." Evidence: the villain's posterior on loose types for the hero goes 0.59 to 0.84 in the image arm vs 0.45 to 0.76 in control, and its EWMA aggression factor for the hero ends at AF 2.62 vs 4.85 in control. The villain is B4, the read-gated exploiter (the paper's "strongest available adversary").

**(2) Seeding cost about -1365 bb/100 over 70 hands and was not repaid within 200 hands. PARTLY SUPPORTED.**
- The -1365 figure: SUPPORTED. Section 5.7, "The arc: real cost, directional recovery": "over the first 70 hands the paired difference image − control is − 1365 bb/100 [ − 3306 , − 302 ] (bootstrap CI entirely negative)."
- "Not repaid within 200 hands": NOT SUPPORTED as worded. The same paragraph says: "After the switch the sign reverses (+554 bb/100 [240, 2303] over hands 70–104 and +341 [−812, 953] thereafter), but 200 hands cannot establish that the harvest repays the seeding (pooled −219 [−1378, 683], p = .64; EV-corrected −87)." The paper's position is that repayment is undetermined at 200 hands, not that it was shown absent. The Discussion (section 6) says the same: "converting a rewritten model into net profit requires a longer harvest window than our 200-hand budget."

**(3) Randomised bet sizes corrupted the opponent's model at no cost. SUPPORTED, with a caveat on "no cost".**
Section 5.7, "Camouflage: corrupting the opponent's model, at no measurable cost."
- Corruption: the mirror's PFR statistic for the hero is 0.165 under camouflage vs 0.271 against plain B4 (−39%), and its narrative profile collapses from about 1900 characters to about 330. The paper also states that the corruption acts on the narrative and statistical layers, not on a measurable size-strength correlation.
- Cost: pooled paired difference camo − B4 = +85.6 bb/100 [−223, 384] (p = 0.61). The paper's wording is "statistically zero", i.e. no significant cost, not zero cost.
- Caveat: the paper says the layer "pays off only against opponents that model the agent back", and the one such opponent (memory mirror) benefit is +89 bb/100 [−618, 848], which it calls "directional evidence, not a claim."

## Game and setup (transfer to six-max)

- Section 3.1 "Matches": heads-up (one hero vs one opponent) unless noted; six-max only in section 5.6. 2000-chip stacks, blinds 5/10 (bb = 10 chips), 200 hands per matchup, stacks reset each hand. All LLM agents and LLM opponents use the same model (glm-5.2).
- Section 5.7 (camouflage and seeding) is not labelled six-max, so by the paper's own rule it is heads-up. This is an inference from section 3.1, not an explicit statement in 5.7.
- Seeding experiment: hero (B4 extension) vs villain (B4), heads-up, 200 hands, seeding phase hands < 70. Single run per arm; the paper gives CIs but no multi-seed replication of the seeding arc.
- Six-max (section 5.6): one opponent per style, 200 hands, memory agent alone earned +1618 bb/100 [232, 3107], and the read-gated agent's profit collapsed. Section 5.6 does not test seeding or camouflage.

Transfer to six-player: the seeding and camouflage results were measured heads-up only. The paper's own six-max result says single-opponent reads do not survive multiway pots, so the heads-up deception numbers should not be assumed to carry over to six-max.

## Other notes

- The paper is a single arXiv v1 from 5 Dec 2026, 9 pages, not peer reviewed as far as the page shows.
- Opponent set for the seeding experiment is the paper's own B4 agent, not a reference or third-party bot.
