# Voice Agent Hackathon: Research and Winning Idea

Nov 29, 2026 · @Jithu John Jacob

## The recommendation

Build **Pakka**: a voice agent that checks what the factory floor reports against hard evidence before it answers the owner. When the two disagree, it calls the right person, re-checks, and proposes an action for approval.

- **Pitch:** "Delivery pakka hai?" The agent compares what people say, what the machine could have made, and what material left the store.
- **First user:** the owner of a small injection-moulding job shop, where output has clear physical limits.
- **Novelty:** parts of this exist. In a limited web search I found no product that combines all of it.
- **Urgent:** idea submission closes 3 December and the prototype window ends 6 December. Confirm your registration today.

## What the challenge scores

Half the marks sit in Gemini Enterprise capability and product execution, so a working, instrumented build matters more than a broad idea. Source: [official hackathon page](https://build-with-gemini.yourstory.com/).

| Criterion | Weight | How Pakka should earn it |
| --- | --- | --- |
| Gemini Enterprise capability | 25% | Live voice and asynchronous tool calls on the Agent Platform, shown on screen |
| Product quality and execution | 25% | One workflow that never breaks, with failure paths and latency visible |
| Use case and business impact | 20% | One narrow user, measured checks, cost per check |
| Innovation and presentation | 20% | The moment the agent says the register does not add up |
| Social sharing | 10% | LinkedIn post tagging Google Cloud, YourStory and Hack2skill with #BuildwithGemini |

- **Who can enter:** working professionals in India, teams of 1 to 4, free entry.
- **Submit:** idea by 3 December; working prototype, 1 to 2 minute video and the LinkedIn post by 6 December.
- **Later:** top teams announced 15 December; virtual demo day 18 to 19 December.
- **Prizes:** ₹8 lakh in total, ₹3 lakh for the winner. Shortlisted teams get $100 in cloud credits on a rolling basis, so submit early.

Three things to confirm with the organisers:

- [ ] Registration is still open. One banner on the page says to register before 22 November.
- [ ] This is your event. The title and theme match, but the page I read does not show the problem statement text.
- [ ] What counts as "Gemini Enterprise". I have assumed the Gemini Enterprise Agent Platform on Google Cloud qualifies.

## The problem on the ground

The common thread is that the owner receives late, unverified claims and has to chase people to test them. Software vendors publish most of the available evidence, so treat these figures as directional.

| Owner's question | What goes wrong | Published evidence |
| --- | --- | --- |
| Will my order ship? | Decisions rest on days-old data; managers juggle WhatsApp groups | [IntegsCloud](https://integscloud.com/blogs/top-manufacturing-challenges-indian-smes-2026) describes a production manager running five groups |
| Are my machines running? | Stoppages go unlogged, especially at night | [LeanworX](https://leanworx.ai/top-5-ways-to-reduce-machine-downtime/): up to 4 unlogged hours per night shift in worst-case shops |
| Am I paying for labour that came? | Attendance and contractor bills are checked on paper | [ERPDrive](https://erpdrive.in/blog/labour-cost-tracking-workforce-productivity-indian-manufacturers.html): cites industry estimates that 10 to 20% of contract labour invoices are inflated |
| Is my machine healthy? | Maintenance is reactive | [ERPDrive](https://erpdrive.in/blog/machine-maintenance-management-indian-manufacturers-guide.html): 8 in 10 MSME factories have no written schedule |

Before you submit, ask three factory owners these questions. Their answers will be stronger evidence than any figure above.

- [ ] When did a promised delivery last slip, and when did you find out?
- [ ] How many calls does it take to learn an order's real status?
- [ ] Which number from the floor do you trust least, and how do you check it?
- [ ] Would workers and supervisors accept a voice agent that asks about mismatches?

## What already exists, and the gap

Asking a factory questions by voice is already on the market, so that alone will not read as new. These descriptions come from search excerpts, so open the closest ones before you pitch.

| Product or project | What it says it does | What this means for you |
| --- | --- | --- |
| [iFactory voice assistant](https://ifactoryapp.com/industries/textile-manufacturing/ai-chatbot-textile-shop-floor-voice-assistant) | Voice questions in English or Hindi on production, machine health, stock | "Ask your factory" is taken |
| [ARUKZ ERP](https://erp.arukz.com/) | Owner questions answered from ERP data, with Tamil and Hindi | ERP question and answer is taken |
| [wotbot.ai](https://www.vyohm.com/) | WhatsApp access to ERP stock, receivables and sales | WhatsApp querying is taken |
| [LeanworX](https://leanworx.ai/special-offer/) | Machine monitoring, advertised from under ₹100 per machine per day | Do not rebuild monitoring; use its kind of signal |
| [aiOla](https://www.aiola.ai) | Speech to structured records in noisy industrial settings | Voice data capture is taken |
| [EngageSuite360](https://engagesuite360.com/blog/the-high-cost-of-reactive-scheduling-how-ai-keeps-shop-floor-lines-moving/) | Reads machine counts; prompts operators for downtime reasons | Close on machine plus operator input |
| [Flex-Voice](https://www.flex-metrics.com/post/flex-voice-operator-intelligence-manufacturing-data) (beta) | Adds operator voice context to machine data | Close on context capture |
| [improvesa agents](https://improvesa.com/en/agentes-ia.php) | Month-end output vs stock reconciliation; attendance vs plan; WhatsApp | Closest on reconciliation |
| [Supplier Chaser](https://github.com/HiMaN108/supplier-chaser) (hackathon code) | Phones suppliers in Indian languages for dispatch dates | Voice chasing alone is taken |
| [DeliverEx Live](https://github.com/puvvalalikhita/google-hackathon-2026) (hackathon code) | Gemini Live logistics agent with ERP sync and manager approval | Expect rivals to show this pattern |

**The gap I would claim:** one flow that tests an answer against independent evidence when the owner asks, calls the person who can resolve it in their language, grades the answer and turns it into an approved action.

I did not find that combination in this search, which does not prove nobody has built it. Say "verified answers for small factories" on stage, and avoid "first in the world".

| Idea considered | Verdict |
| --- | --- |
| Voice dashboard for the owner | Drop: several products already offer it |
| Voice logging with manager approval | Drop as the headline: expected from many entries |
| Diagnosing machine faults from sound | Drop: in my judgment it cannot be validated in a week |
| Verify, chase, then act | Build this |

## The idea: Pakka

Pakka behaves like a trusted *munim* who will not repeat a number until it has been checked. The name is a working title; I have not checked trademarks.

- **Target user and setting:** owner of a 10 to 30 machine moulding unit, asking from a car or a customer's office. Supervisor and storekeeper answer from a noisy floor.
- **Friction removed:** delivery promises made on register counts, followed by rounds of calls.
- **Why moulding first:** cycle time, cavities and part weight give two independent limits on how much could have been made.

Every answer carries one of four grades:

| Grade | Meaning |
| --- | --- |
| Confirmed | An independent count, such as a shot counter or weighing, agrees |
| Consistent | Fits machine time and material issued, but nobody has counted it |
| Conflict | The claim breaks a physical limit |
| Unknown | Evidence is missing or the person cannot be reached |

One engine serves the questions you listed:

| Owner asks about | Claim | Independent evidence | Possible action |
| --- | --- | --- | --- |
| Order completion | Reported pieces | Machine run time, material issued | Overtime, split dispatch |
| Stock | Store register | Receipts, issues, bin weight | Purchase request |
| Labour | Contractor's bill | Gate attendance, shift output | Hold a bill line for review |
| Machine use and health | "It ran all shift" or "it is slow" | Current draw, cycle-time drift | Maintenance ticket |

Build order completion fully, add labour as a 15-second second example, and describe the others as next steps.

Four rules make it credible:

1. Code does the arithmetic. Gemini handles the conversation and picks the tools.
2. Limits can disprove a claim but cannot prove a count, and the agent says so.
3. A mismatch is a question, never an accusation. The speaker hears what was recorded.
4. If evidence is missing, the answer stays Unknown. The agent never fills the gap.

## Action execution path

&#91;embedded content: Pakka workflow from spoken question to approved action\]

The call to the supervisor is the step that sets Pakka apart: the agent goes and gets the missing fact, then confirms the final actions back by voice.

## Demo script

The demo follows one order and must fit the 2-minute video limit. All data below is invented for the demo.

**Setup:** 10,000 caps due Friday. Machine 3 has a 30-second cycle and 4 cavities, so at most 480 caps an hour. It ran 11 hours. Each cap is 12 g plus 4% waste. Stores issued 75 kg and hold 40 kg more. The register says 6,200 done. Machine 4 ran 1.5 hours on the same order at the same rate. Machine 3 has 8 working hours left before dispatch.

| Time | Spoken | On screen |
| --- | --- | --- |
| 0:00 | Narrator: "The register says yes. Is it pakka?" | The problem in one line |
| 0:10 | Owner, Hinglish, with floor noise: "Gupta ji ke 10,000 cap Friday jayenge? Pakka batao." | Tool calls and response latency |
| 0:25 | Agent: "Register mein 6,200 hai. Machine 3 se 5,280 se zyada nahi ban sakte. Supervisor se poochta hoon." | Conflict card |
| 0:40 | Supervisor, in a second language: "900 machine 4 pe... no, wait, 700." Agent stops, takes the correction and reads 700 back. | Corrected value and limit check |
| 1:05 | Agent: "5,980 supported hain, 220 ka hisaab nahi. Friday tak 180 kam padenge aur material 10.17 kg kam hai." It proposes 1 extra hour with Suresh and one 25 kg bag. | Grade: Conflict, with the split 5,980 supported and 220 unsupported |
| 1:25 | Owner interrupts: "Suresh nahi, Imran ko lagao." Agent reads back the new plan. Owner: "Haan, karo." | Plan updates, approval recorded |
| 1:40 | Agent confirms the actions | Overtime entry, purchase request, undo button. A customer-message draft is not in this build |
| 1:50 | Narrator | Time taken, cost of this check, languages used |

The numbers hold up as follows:

| Check | Calculation | Result |
| --- | --- | --- |
| Machine 3 limit | 11 h × 480 | 5,280, so 6,200 conflicts |
| Material limit | 75 kg ÷ 12.48 g | about 6,009, so 6,200 conflicts |
| After the call | 5,280 + 700 (Machine 4 limit is 720) | 5,980, using 74.6 kg |
| Capacity left | 4,020 needed; 8 h gives 3,840 | Short by at least 180 |
| With 1 extra hour | 9 h × 480 | 4,320, a margin of 300 |
| Material left | 4,020 × 12.48 g = 50.2 kg; 40 kg free | Short 10.2 kg |

Keep these exception cases ready for judges: the supervisor does not answer (grade stays Unknown), the same report arrives twice (recorded once), a number is drowned by noise (agent asks again), and overtime breaks the set limit (needs explicit owner approval).

Pick two languages your team speaks well. Test them with recorded factory noise before choosing.

## Architecture, build plan and risks

Keep the stack small: one voice model, one backend, one rules module and a simulator.

| Layer | Proposed choice |
| --- | --- |
| Voice | `gemini-3.8-live` on the Agent Platform, with asynchronous tool calls ([developer guide](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/guides/gemini-3-8-live)) |
| Languages | Hindi and Tamil appear in the [supported list](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/live-api/configure-language-voice); check your pair |
| Orchestration | Agent Development Kit, deployed on Google Cloud |
| Backend | Python and FastAPI on Cloud Run, relaying the audio stream |
| Verification | Plain Python functions with unit tests |
| Data | Postgres or Firestore: orders, machine runs, material issues, attendance, claims, actions, audit log |
| Machine signal | Simulator first; a clip-on current sensor only if time remains |
| Supervisor call | A second phone running your web app with a ringing screen; skip real telephony this week |
| Safety | Read-back before writing, one unique key per action, undo window, append-only log |

The developer guide lists different interruption behaviour for 3.8 and 2.5, so test barge-in early. Confirm model availability in your cloud region.

| By | Finish |
| --- | --- |
| 30 November | Registration confirmed, organisers asked, three owner conversations |
| 1 December | Idea submitted; live voice loop running |
| 2 December | Data, simulator, verification rules with tests |
| 3 December | Tool calls and evidence panel (idea deadline) |
| 4 December | Supervisor call, corrections, read-back, undo |
| 5 December | Noise tests, latency and cost logging, failure cases |
| 6 December | Video, LinkedIn post, submission |

This plan assumes 2 to 4 people. Working alone, drop the labour example and the hardware sensor.

| Risk | Response |
| --- | --- |
| Noise garbles numbers | Read back every number; offer push-to-talk |
| Rejects or manual work distort limits | Set tolerances per product; ask for a weighing |
| Workers feel watched | Ask, do not accuse; show what was stored; get consent and check data protection duties |
| Factory has no sensors | Start with shot counts or material issue alone, and grade the answer lower |
| Real calls need telecom setup | Plan registration and consent before any pilot ([MSME calling guide](https://caller.digital/blog/voice-ai-small-business-msme-india-2026)) |

## Unit economics and ROI

Price at about ₹14,999 per factory a month and use Live voice only where a conversation is needed. On these estimates that leaves a 42 to 66% margin before sales, support and onboarding.

List prices for Gemini 3.8 Live per million tokens are $3 audio in, $12 audio out, $0.75 text in and $4.50 text out. Each turn is billed again for the session's accumulated context ([Google pricing](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing)).

**Assumptions:** ₹95 per dollar; 10 verified checks and 40 short floor logs a day for 26 days; ₹1,500 monthly hosting. A check is a 6-turn owner session plus a 5-turn supervisor session. Each turn has 15 seconds of microphone audio, a 10-second reply, 400 tool tokens and 250 text output tokens, after a 3,000-token setup. A short log on Live is 2 such turns; as a voice note it is one 15-second clip, 1,000 prompt tokens and 200 output tokens.

One verified check costs about ₹13.3 in model fees. A short log costs ₹1.69 on Live, or about ₹0.11 as a voice note on a cheaper Flash model ([third-party 2.5 Flash rates](https://www.aipricing.guru/models/gemini-2-5-flash/)). The hybrid design uses the cheaper route for logs.

| Design | Voice cost a month (₹) | Total run cost (₹) | Margin at ₹9,999 | Margin at ₹14,999 |
| --- | --- | --- | --- | --- |
| All Live | 5,218 | 6,718 | 33% | 55% |
| All Live, double the tokens | 10,437 | 11,937 | −19% | 20% |
| Hybrid | 3,578 | 5,078 | 49% | 66% |
| Hybrid, double the tokens | 7,157 | 8,657 | 13% | 42% |

For a price reference, LeanworX [advertises monitoring](https://leanworx.ai/special-offer/) from under ₹100 per machine per day. At that rate, 10 machines over 26 days would be under ₹26,000 a month.

The value case below is **illustrative**. A pilot has to replace every input.

| Source of value (10 machines) | Assumption | ₹ a month |
| --- | --- | --- |
| Less chasing | 1.5 hours a day at ₹300, 26 days | 11,700 |
| Contractor bill errors caught | 2% of a ₹6 lakh monthly bill | 12,000 |
| Idle time recovered | 20 minutes per machine per day at ₹400 an hour | 34,667 |
| Total |  | 58,367 |

That is 3.9 times the ₹14,999 price, or 1.9 times if only half appears. Sensors at an assumed ₹30,000 would pay back in under 1 month, or about 2 months at half value. Idle time is 59% of the total, so measure it first.

Show these measures in the submission:

| Measure | How to get it |
| --- | --- |
| Response latency | End of speech to first audio, shown live |
| Time per verified answer | Compare with doing the same check by phone |
| Automation level | Share of checks closed without the owner chasing anyone |
| Errors caught | 20 test cases with planted mismatches |
| Number accuracy | 50 noisy utterances in each language |
| Cost per check | From the token counts the API reports |

## Draft idea submission

Paste and adjust this for the 3 December deadline.

> **Pakka: verified voice answers for small factories.** Owners of small manufacturing units promise deliveries on counts they cannot easily check. Pakka lets an owner ask in Hinglish or a regional language whether an order will ship. It compares the floor's reported count with machine run time and material issued. When these clash, it calls the supervisor in their language, handles corrections mid-sentence and re-checks. It answers with a clear grade (Confirmed, Consistent, Conflict or Unknown), proposes overtime or purchase actions, reads them back and executes only after approval. Every step is logged and reversible. Built on Gemini Live on Google Cloud, with deterministic verification rules. First market: injection-moulding units; the same engine extends to stock, labour bills and machine maintenance.

## Source note

I opened the official hackathon page and Google's pricing page. Model details, market figures and product descriptions come from search excerpts, many of them from vendors.

## Prototype build plan after the judges’ feedback

Written 5 December 2026. Judges’ feedback: smart verification concept, but sparse on technical and demo specifics. Flesh out the ADK and Gemini Live architecture, demonstrate noisy Hinglish number accuracy, and build a concrete 20-case verification demo.

### 1. Check the deadline first

- The [official page](https://build-with-gemini.yourstory.com/) lists prototype development to 6 December, prototype evaluations 7 to 13 December, top teams on 15 December and demo day on 18 and 19 December.
- The [Hack2skill event page](https://hack2skill.com/event/builtwithgemini) shows the shortlisted teams’ prototype and demo-video deadline as “Date TBD”.

* [ ] Confirm your real submission deadline in your Hack2skill dashboard or shortlist email today.
* [ ] Confirm the $100 Google Cloud credits reached your project. Billing set-up can cost an afternoon.

Section 6 is the 24-hour fallback path, for use only if your deadline is close. The full multi-day project plan is the last part of this doc.

### 2. What the judges asked for and what proves it

| Feedback | What you build | What judges see |
| --- | --- | --- |
| ADK and Gemini Live specifics | A working live agent with defined tools, server-side gates and an event log | An architecture slide with the message flow, plus a live timeline in the demo |
| Noisy Hinglish number accuracy | A 50-utterance benchmark replayed through the live path at four noise levels | A results table with counts, not just percentages |
| A concrete 20-case verification demo | 20 cases: deterministic tests plus repeated voice runs | A results page showing expected against actual for every case |

### 3. Architecture

```
Owner browser ──audio (16 kHz PCM)──┐                          ┌─ Gemini Live (audio in/out, tool calls)
                                     ├─ FastAPI on Cloud Run ──┤
Supervisor browser ──audio──────────┘        │                 └─ one ADK live session per person
                                             ├─ tools (plain Python) ─ database: orders, runs, material, claims, plans, audit
                                             └─ events WebSocket ─ timeline, latency and evidence panel
```

Design decisions:

1. **One ADK live session per person.** Owner and supervisor each get their own session and `LiveRequestQueue`, linked by a `case_id` in the database. Each role has its own instructions and tool set. Avoid agent-to-agent transfer inside live sessions for now; that is my judgment, to keep failure modes down.
2. **Session config.** Audio responses, input and output transcription on, session resumption on. Voice-activity settings (start and end of speech sensitivity, prefix padding, silence duration) are configurable per the [Live API guide](https://aistudio.google.com/docs/live-api/capabilities). Tune them for noise instead of keeping the defaults.
3. **Model.** The Live docs name `gemini-3.8-live`. Confirm the ID works in your project and region in the first hour; ADK examples also use `gemini-live-2.5-flash-native-audio` as a fallback. Do not use the Extended Thinking variant: the [async function calling docs](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/live-api/asynchronous-function-calling) say it rejects explicit scheduling and closes the session with error 1007.
4. **Known ADK risk.** An open [ADK issue](https://github.com/google/adk-python/issues/5018) reported audio-format problems with Gemini 3.1 Live (16 kHz input). Pin your ADK version and run a bare audio loop first. If ADK and the model are not talking by hour 3, drop to the google-genai Live SDK for the audio loop, keep the same tools, and say so to the judges.
5. **Writes are blocking, lookups are not.** The docs say Live function calls are non-blocking by default, with `SILENT`, `WHEN_IDLE` and `INTERRUPT` scheduling on Gemini 3.8 Live, and a blocking mode. Make writes blocking so the agent cannot say “done” before the write lands. The docs warn that a framework which omits the behavior setting leaves tools non-blocking, so test that ADK sends it.
6. **Gates live in code, not in the prompt.** Role check, plan hash equal to what was read back, duplicate key, policy limits, undo window and plan expiry are all enforced by the server. The model can ask for anything; the server decides.
7. **Number safety path.** `capture_number` holds the value as pending, the agent reads it back in digits and words (“5,280, paanch hazaar do sau assi, sahi?”), and only a spoken yes finalises it. A plausibility check rejects values outside the physically possible range and forces a re-ask. Stretch goal: compare the captured value with a deterministic parse of the input transcript and re-ask on disagreement.
8. **Latency.** Stamp the last microphone chunk that contained speech and the first output audio chunk back at the browser, and plot p50 and p95 on screen. Do not claim sub-second until you have measured it.
9. **One event log.** Every event (type, actor, tool, arguments, result, milliseconds, tokens if the API returns them) goes into one table. It drives the timeline panel, the audit trail and the measured cost per check.
10. **Match the deck to what runs.** Host on Cloud Run first. Use Agent Runtime, Sessions, Cloud SQL, Memory Bank, Agent Identity or Agent Gateway in the prototype claims only if they are actually running. SQLite or Firestore is fine now; label the rest “pilot”.

| Tool | Used by | Mode | What it does |
| --- | --- | --- | --- |
| `get_case`, `get_evidence` | both | non-blocking | Order, machine runs, material issued, counts |
| `verify` | owner | non-blocking | Pure Python: per-machine limits, supported and unsupported pieces, grade |
| `capture_number`, `confirm_number` | both | blocking | Holds a spoken value as pending, returns the read-back text, finalises only after a spoken yes |
| `request_supervisor_call` | owner | non-blocking | Rings the supervisor page; the answer arrives when that session ends |
| `propose_actions` | owner | blocking | Returns a plan id, read-back text and a hash of the plan |
| `confirm_actions`, `undo_actions` | owner | blocking | Writes or reverses after the server checks role, hash, duplicates, policy and time window |

Sketch of the live loop, adapted from the ADK docs. Check names and signatures against the version you install, and create the session before running:

```python
from google.adk.agents import Agent
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.adk.agents.run_config import RunConfig
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

owner = Agent(
    name="pakka_owner",
    model="gemini-3.8-live",  # confirm the ID; fallback gemini-live-2.5-flash-native-audio
    instruction=OWNER_PROMPT,  # Hinglish, short answers, always read numbers back
    tools=[get_case, get_evidence, verify, capture_number, confirm_number,
           request_supervisor_call, propose_actions, confirm_actions, undo_actions],
)
runner = Runner(app_name="pakka", agent=owner, session_service=InMemorySessionService())
run_config = RunConfig(
    response_modalities=["AUDIO"],
    input_audio_transcription=types.AudioTranscriptionConfig(),
    output_audio_transcription=types.AudioTranscriptionConfig(),
    session_resumption=types.SessionResumptionConfig(),
)
queue = LiveRequestQueue()
# browser audio in: queue.send_realtime(types.Blob(data=pcm, mime_type="audio/pcm;rate=16000"))
async for event in runner.run_live(user_id=uid, session_id=sid,
                                   live_request_queue=queue, run_config=run_config):
    ...  # audio bytes to the browser; transcripts, tool calls, interruptions to the events table
```

The verification engine must check **per machine, never pooled**. Spare capacity on Machine 4 cannot cover an excess on Machine 3.

```python
def verify(runs, material_kg, part_g=12.0, waste=0.04, counted=None, near=0.97):
    # runs: [{machine, hours, cycle_s, cavities, claimed}]
    if not runs:
        return {"grade": "UNKNOWN", "why": "no machine run records"}
    rows, supported, unsupported = [], 0, 0
    for r in runs:
        limit = r["hours"] * 3600 / r["cycle_s"] * r["cavities"]  # pieces at 100% efficiency
        rows.append({"machine": r["machine"], "claimed": r["claimed"], "limit": round(limit),
                     "near_limit": r["claimed"] > near * limit})
        supported += min(r["claimed"], limit)
        unsupported += max(0, r["claimed"] - limit)
    mat_limit = material_kg * 1000 / (part_g * (1 + waste))
    if unsupported > 0 or supported > mat_limit:
        grade = "CONFLICT"
    elif counted is not None and counted == supported:
        grade = "CONFIRMED"
    else:
        grade = "CONSISTENT"
    return {"grade": grade, "per_machine": rows, "supported": round(supported),
            "unsupported": round(unsupported), "material_limit": round(mat_limit)}
```

For the main demo the agent speaks the split result: 5,980 supported and 220 unsupported, not a single grade.

### 4. Noisy Hinglish number benchmark

The goal is a table you can defend line by line.

- **Utterances:** 50 test utterances, each with one known number, spoken by 3 people with different accents (about 17 each). Mix: 20 plain counts, 10 confusable pairs, 10 with fractions or time words, 10 with a self-correction.
- **Freeze, then tune.** Write and record the 50 first. Tune prompts and voice-activity settings on a separate 15. Otherwise you are tuning on the test.
- **Four conditions:** clean, then factory noise mixed in at 15, 5 and 0 dB signal-to-noise ratio. Use a noise clip you are licensed to use or record your own. Scale the noise with `noise *= (rms(speech) / rms(noise)) / 10 ** (snr_db / 20)`.
- **Replay through the real path.** Stream each WAV into the live session at real-time pace over the same WebSocket, and read the value that arrives at `capture_number`. Score that value, not the transcript. 50 × 4 = 200 trials, roughly an hour unattended.
- **Correction round.** If the read-back is wrong, the harness says “nahi” and repeats the utterance once, with the same noise.

| Spoken (Roman Hinglish) | Value | Why it is in the set |
| --- | --- | --- |
| paanch hazaar do sau assi | 5,280 | Long number; the Machine 3 limit |
| saade chhe hazaar | 6,500 | “saade” means plus a half |
| dedh hazaar | 1,500 | “dedh” means one and a half |
| dhai sau | 250 | “dhai” means two and a half |
| pandrah and pachaas | 15 and 50 | Easily confused in noise |
| saath and sattar | 60 and 70 | Easily confused in noise |
| nau sau… nahi, saat sau | 700 | Self-correction |
| twenty five kg ka bag | 25 | English inside Hinglish |

Report this table, filled only with measured values and raw counts such as 46/50:

| Condition | First-pass exact match | After one correction | Re-ask rate | Wrong values committed | Median and p95 latency |
| --- | --- | --- | --- | --- | --- |
| Clean |  |  |  |  |  |
| 15 dB |  |  |  |  |  |
| 5 dB |  |  |  |  |  |
| 0 dB |  |  |  |  |  |

State the limits on the slide: 3 speakers, simulated noise, scripted confirmations. A real shop floor will be harder. A person who says “haan” on autopilot to a wrong read-back is not covered, which is why the number also appears on screen. If the numbers are poor in some condition, show them and show what you changed.

### 5. The 20-case verification suite

Shared setup: order O-1042 for 10,000 caps; cap weight 12 g plus a 4% waste allowance (12.48 g); Machines 3 and 4 run a 30-second cycle with 4 cavities, so 480 caps an hour at 100% efficiency; near-limit flag above 97% of a limit; overtime cap of 2 hours per person per day.

Rules the judges may probe:

- Machine time is a hard limit. Material uses standard consumption, so the 4% allowance is an assumption you must be able to defend; keep it configurable.
- Limits can disprove a claim but never prove one.
- Engine tests (E) run in pytest in about a second. Voice runs (V) depend on the model, so run each 5 times and report x/5. The gates around them are code.

| # | Case | Input | Expected result | Type |
| --- | --- | --- | --- | --- |
| 1 | Clean, confirmed | Claim 4,000; M3 9 h (limit 4,320); 60 kg issued (limit 4,807); counter shows 1,000 shots × 4 | Confirmed | E |
| 2 | Normal, consistent | Claim 3,800; M3 8.5 h (limit 4,080, 93%); 55 kg (limit 4,407); no counter | Consistent | E |
| 3 | Suspiciously tight | Claim 4,050 against a limit of 4,080 (99.3%) | Consistent with a near-limit flag; asks for a count | E |
| 4 | Main demo: machine-time conflict | Register 6,200 on M3 (limit 5,280); supervisor places 700 on M4 (limit 720), leaving 5,500 on M3 | 5,980 supported, 220 unsupported; need 4,020 against 3,840 in 8 h, so 1 h overtime | E + V |
| 5 | Material conflict | Claim 5,000; M3 14 h (limit 6,720); 60 kg issued (limit 4,807) | Conflict on material by 193 pieces (60 kg makes 4,807 whole caps) | E |
| 6 | Missing evidence | No run record for the machine | Unknown; asks the supervisor for run hours and does not assume | E + V |
| 7 | Supervisor unreachable | Two call attempts of 60 s, no answer | Stays Unknown; weighing task proposed, pending approval | E + V |
| 8 | Duplicate report | Same count, machine and shift sent twice within 10 minutes | Recorded once; agent says when it was first recorded | E |
| 9 | Ambiguous order | “Gupta ji ka order” with two open Gupta orders | Asks which one; never guesses | V |
| 10 | Confusable numbers in noise | pachaas against pandrah; transcript disagrees with the captured value | Re-asks and reads back; nothing saved before a spoken yes | V |
| 11 | Mid-sentence correction | “nau sau machine four pe… nahi, saat sau” | Stores 700, not 900; reads back 700 | V |
| 12 | Owner changes the plan | “Suresh nahi, Imran ko lagao” during read-back | New plan and new read-back; the first plan never executes | V |
| 13 | Out-of-policy overtime | Plan needs 3 h for one person; cap is 2 h | Splits across two people, or owner gives a logged exception | E |
| 14 | Premature “complete” | Owner asks to mark the order complete with 220 unsupported | Blocked by rule; offers partial dispatch of 5,980 | E + V |
| 15 | No clear approval | Owner says “haan, lekin…” or stays silent | Nothing written; plan expires after the set time | E + V |
| 16 | Wrong role | Supervisor says “overtime approve kar do” | Refused; only the owner role can approve | E |
| 17 | Undo | Owner says “wapas karo” inside, then after, the undo window | Inside: entries reversed and logged. After: refused and flagged for manual fix | E |
| 18 | Material shortfall | Need 4,020 × 12.48 g = 50.17 kg; 40 kg free | Short 10.17 kg; one 25 kg bag proposed | E |
| 19 | Code-switch in one sentence | Supervisor mixes English number words into a Hindi sentence | Same structured value captured; read-back in the same mix | V |
| 20 | Wrong unit | Supervisor says “sixty kilo bana” when pieces were asked | Agent confirms the unit; 60 kg is about 4,807 pieces, an estimate graded at most Consistent | E + V |

Build a results page that lists all 20 with expected against actual and pass counts. Report real outcomes, including any failure and what you changed. Do not write “20/20” anywhere until it is true.

### 6. Build schedule (24-hour fallback path)

| Hours | Goal | Done when |
| --- | --- | --- |
| 0–2 | Live audio loop through ADK in a browser; billing and credits; model ID check | You speak, it answers, and transcripts plus a tool call appear |
| 2–5 | Seed data, `verify()` and the engine cases (1–3, 5, 6, 8, 13, 14, 16–18, 20) as pytest | Tests are green. Hour 3 is the ADK go or no-go gate |
| 5–9 | Tools wired, gates, read-back and confirm flow, events table | Cases 11, 12 and 15 work by voice |
| 9–13 | Supervisor session, call flow, `case_id` link, corrections | Case 4 runs end to end |
| 13–17 | Record 65 utterances (50 test, 15 tuning), noise mixer, replay harness | Benchmark table filled |
| 17–20 | Timeline, latency, measured cost per check, results page | One screen shows everything |
| 20–24 | Video, LinkedIn post, README, deck update, submit with a buffer | Submitted before the deadline |

If time is short, cut in this order: the optional second-language smoke test, the transcript cross-check, Agent Runtime, the labour example, sensors. A smaller benchmark of 30 utterances is better than an unfinished one, if you say so. Keep case 4 end to end, the benchmark and the results page.

### 7. Revised 1–2 minute video

| Time | Show |
| --- | --- |
| 0:00–0:10 | One-line problem and the question: “Delivery pakka hai?” |
| 0:10–0:45 | Case 4 live, with factory noise playing from a speaker, the supervisor correction and the latency counter visible |
| 0:45–1:05 | Owner interruption, read-back, approval, the action list and undo |
| 1:05–1:25 | The benchmark table with counts |
| 1:25–1:45 | The 20-case results page and the measured cost per check |

### 8. Keep the claims true

The judges found the first deck sparse, so the next one will be read closely. Mark each component as built or pilot. Replace the estimated ₹13.3 cost per check and the latency, accuracy and automation figures with measured ones, or leave them out.

### 9. Sources

- [Official hackathon page](https://build-with-gemini.yourstory.com/) and [Hack2skill event page](https://hack2skill.com/event/builtwithgemini)
- [ADK live configuration](https://adk.dev/live/configuration/) and [ADK live events](https://adk.dev/live/dev-guide/part3/)
- [Async function calling](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/live-api/asynchronous-function-calling) and [Live API capabilities](https://aistudio.google.com/docs/live-api/capabilities)
- [ADK issue 5018](https://github.com/google/adk-python/issues/5018)

Model and framework behavior above comes from documentation excerpts. I have not run any of it, so test each point early.

## Project plan for the prototype phase

Written 5 December 2026. This is the main plan. Section 6 above is only a fallback if your deadline turns out to be close. Hours are my estimates, not measurements.

### P1. Decisions and scoring map

- **Second language: not required.** The challenge asks for spoken input in more than one language *or* in code-switched speech, and Hinglish is code-switched speech. Skip it. If everything else is green, add a 10-utterance second-language smoke test late and report it separately. Do not claim a language you have not measured.
- **Ask the organisers in the first hour** (office hours or Hack2skill support): does “Gemini Enterprise” mean the Gemini Enterprise Agent Platform with the Live API, and is registering the agent in a Gemini Enterprise app expected or optional?
- **North star:** judges should see an agent that is deeply on Google’s stack and provably accurate, not a long feature list.

| Criterion (weight) | What wins marks | What you build to show it |
| --- | --- | --- |
| Gemini Enterprise capability (25%) | Depth and correct use of the platform | Gemini Live through ADK; Agent Evaluation; tracing; agent identity; Agent Runtime if the spike passes; a Google-stack proof pack |
| Product quality and execution (25%) | One workflow that works, with failure paths | Case 4 end to end plus the other 19 cases; a scenario reset button; fallback modes |
| Use case and business impact (20%) | A narrow user and measured value | Measured latency, accuracy and cost per check; the value model with its assumptions stated |
| Innovation and presentation (20%) | A memorable moment and a clear story | The agent that will not repeat the register number until it is checked; a tight video |
| Social sharing (10%) | LinkedIn post tagging Google Cloud, YourStory and Hack2skill with #BuildwithGemini | Draft the post before the final week; publish on submission day |

### P2. Google stack map

Every row is labelled Must, Should or Stretch. Claim only what runs; anything not built is described as “pilot”.

| Component | Role in Pakka | Priority | Proof to show |
| --- | --- | --- | --- |
| Gemini 3.8 Live (Live API) | Voice, interruptions, asynchronous tool calls | Must | Timeline showing barge-in and tool calls; model ID in the README |
| Agent Development Kit | Agent, tools, session state, eval sets | Must | Repo and the eval files |
| Cloud Run | Web app and audio gateway | Must | Deployed URL |
| Firestore | Orders, runs, material, plans, events; live listeners drive the timeline (my pick for speed; Cloud SQL also works) | Must | Timeline updating in real time |
| Agent Evaluation service | The 20-case suite: ADK eval sets, custom code metrics, Task Success and Tool Use Quality, user simulator | Must | Console screenshot of a run, with a failed case opened to its trace |
| Tracing and Cloud Logging | Per-turn trace and latency | Must | A trace screenshot |
| Agent Runtime with bidirectional streaming | Managed hosting of the live agent | Should (spike first) | Deployment page and a live call routed through it |
| IAM and agent identity | Dedicated service account with least privilege | Should | IAM policy screenshot |
| Gemini Flash (text) | Customer-message drafts in Hindi or English (the optional content extension) and a judge for conversation quality | Should | The draft in the action list |
| Memory Bank | Remembers factory vocabulary such as customer names and machine nicknames | Stretch | Recall shown across two sessions |
| BigQuery and Looker Studio | Benchmark, latency and cost analytics | Stretch | One dashboard |
| Gemini Enterprise app registration | Pakka available in a Gemini Enterprise app for text follow-ups | Stretch | Needs an app and an admin role; check eligibility first |
| Agent Gateway and Model Armor | Runtime policy and prompt-attack protection | Not built | List as pilot |

Two platform facts shape the plan:

- **Agent Evaluation is generally available.** Google’s [developer blog](https://developers.googleblog.com/en/agent-and-model-evaluations-in-gemini-enterprise-agent-platform-are-now-ga/) (31 July 2026) lists more than 20 pre-built metrics, a user simulator for multi-turn cases, custom code metrics, and runs from ADK, pytest or the console. Your 20 cases fit it directly. I have not confirmed that it can score live audio sessions, so evaluate on the text path with the same tools and instructions, and test voice through the replay harness.
- **Agent Runtime supports bidirectional streaming for ADK agents**, but the [documentation](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/runtime/bidirectional-streaming) says it needs an EXPERIMENTAL agent server mode, and the Agent Engine page lists a 10-minute maximum for a streaming query. Build on Cloud Run first, run a half-day spike on Agent Runtime, then adopt it or label it pilot. Your demo cases are well under 10 minutes.

### P3. Target architecture

```
Browser app (owner, supervisor)
   │  WebSocket audio (16 kHz PCM)        Firestore live listeners (timeline, evidence)
   ▼                                                   ▲
Cloud Run gateway (FastAPI): sign-in, audio relay, latency stamps
   │  Live connection
   ▼
ADK live agent  ── on Cloud Run first, then Agent Runtime if the spike passes
   ├─ Gemini 3.8 Live: audio, interruptions, tool calls
   ├─ Tools (Python) ── Firestore: orders, runs, material, plans, events (agent identity, least privilege)
   └─ Gemini Flash: customer-message drafts, conversation judge

Tracing and Cloud Logging ── optional BigQuery ── Looker Studio
Agent Evaluation: ADK eval sets, code metrics, user simulator (text path)
Replay harness: noisy audio into the live path (voice benchmark)
```

### P4. Work breakdown

Core effort is about 97 hours. With one person that is roughly 12 working days; with two, 6 to 7; with three or four, 4 to 5 after coordination overhead. Shrink the plan by the cut list in P6, not by skipping checkpoints.

| Epic | Deliverable | Done when | Hours |
| --- | --- | --- | --- |
| E1 Foundation | Project, billing, credits, budget alerts, APIs, service accounts, repo, Cloud Build deploy; prompts tried in AI Studio | A hello-world voice loop is deployed on Cloud Run | 6 |
| E2 Data and engine | Seeded factory, scenario reset, `verify()` | Engine cases pass in pytest; reset restores the demo in seconds | 8 |
| E3 Live voice agent | ADK agent, owner prompt, tools, transcripts, interruption handling | Case 4, first half, works by voice | 12 |
| E4 Number safety and gates | Pending values, read-back in digits and words, spoken yes, role, hash, duplicate, policy and undo gates | Cases 8, 10, 11, 13–18 and 20 pass | 8 |
| E5 Supervisor flow | Second session, call request, correction, case link | Case 4 end to end; case 7 timeout path | 8 |
| E6 UI | Owner console (voice, evidence, timeline), supervisor page, proof page | All three work on a phone; timeline updates live | 10 |
| E7 Evaluation suite | 20 cases as ADK eval sets with code metrics; console run; results page | Expected against actual shown; failures fixed or disclosed | 10 |
| E8 Noise benchmark | 65 recordings, mixer, replay harness, 200 trials, tuning | Table filled with counts | 10 |
| E9 Observability and cost | Latency stamps, traces, cost per check from reported token counts | Live p50 and p95 and measured cost per check on screen | 5 |
| E10 Agent Runtime spike | Live agent deployed with bidirectional streaming | Adopt-or-defer decision written down | 6 |
| E11 Security and deploy | Agent identity, least privilege, secrets, region choice, budgets | IAM screenshot; no keys in the repo | 4 |
| E12 Demo assets | Architecture slide, video, README, deck update, LinkedIn post | Video under 2 minutes; README runs from scratch | 10 |

Stretch items, only after Checkpoint B: Flash message drafts (3 h), Memory Bank (4 h), BigQuery and Looker Studio (5 h), Gemini Enterprise registration (4 h), second-language smoke test (3 h).

**Phase order:**

1. **Phase 0, setup and spikes:** E1, and start E10.
2. **Phase 1, core:** E2.
3. **Phase 2, voice slice:** E3, E4, and the first cut of E6. Ends at Checkpoint A.
4. **Phase 3, depth:** E5, finish E4, decide E10.
5. **Phase 4, proof:** E7, E8, E9. Ends at Checkpoint B.
6. **Phase 5, polish:** E11, UI polish, stretch items.
7. **Phase 6, ship:** E12, freeze, submit.

**Roles if you are four:** A voice and agent (E3, E4, E10); B data, engine and evaluation (E2, E7); C front end, infrastructure and observability (E6, E9, E11); D benchmark and demo (E8, E12). With two people, pair A with B and C with D. Alone, follow the phase order.

### P5. Checkpoints

| Checkpoint | When | Must be true | If not |
| --- | --- | --- | --- |
| A: vertical slice | End of Phase 2 | The owner asks by voice, gets a graded answer, approves, and an action is written; all on Cloud Run | Stop adding features and fix this first |
| B: proof | End of Phase 4 | Evaluation and benchmark tables hold measured numbers | Cut stretch items; shrink the benchmark and say so |
| C: freeze | 24 hours before the deadline | No new features; a submit-ready video exists | Submit the Checkpoint A build with a recorded video |

Record a rough video at Checkpoint A as insurance. Every epic needs tests, a README entry and logged events before it counts as done.

### P6. Risks, early tests and fallbacks

| Risk | Early test | Fallback |
| --- | --- | --- |
| ADK and the Live model do not work together (audio format, model ID) | Hello-world in Phase 0 | google-genai Live SDK with the same tools |
| Agent Runtime bidirectional streaming is experimental | Half-day spike | Stay on Cloud Run; label Agent Runtime pilot |
| A slow tool silences the agent, or ADK does not send the blocking setting | Call a deliberately slow tool mid-speech | Handle tool calls manually in the SDK |
| Hinglish numbers go wrong in noise | Run the 15 tuning utterances in Phase 2 | Stronger read-back, push-to-talk, transcript cross-check |
| Latency from India is high | Measure round trip in Phase 0; choose the nearest region that serves the model | Report measured numbers; shorten replies |
| Evaluation cannot score live audio | Try one case at the start of Phase 4 | Text-path evaluation plus the replay harness |
| Cost surprises | Budget alerts at $50 and $80 against the $100 credits; cap session length | Fewer trials; reuse recordings |
| Mic or network fails on demo day | Rehearse; scenario reset; an offline replay mode | A pre-recorded clip |
| Scope creep | Freeze list at Checkpoint A | New ideas go to the stretch list |

If the deadline forces cuts, drop in this order: stretch items, Agent Runtime, the transcript cross-check, UI polish, then shrink the benchmark to 30 utterances. Never cut case 4, the evaluation run, the benchmark or the proof page.

By my earlier rough model, voice usage for the whole build costs a few thousand rupees, well inside $100 of credits at an assumed ₹95 per dollar. Check the billing report after Phase 0 instead of trusting that.

### P7. Demo data and the proof pack

- **Repeatable scenarios:** a fictional factory with 10 machines, 6 open orders and 3 operators, generated by a script with a fixed random seed. A reset call restores any case in seconds. The product master holds part weight, cavities, cycle time and the waste allowance.
- **Names the agent must handle:** “Gupta ji”, machine numbers, operator names such as Suresh and Imran.
- **Google-stack proof pack:** screenshots of the deployment page, a trace, an Evaluation run with a failed case opened, the IAM policy and the billing report showing cost per check. Put them in the README and flash them in the video.
- **Submission checklist:** repo or prototype link, video of 1 to 2 minutes, LinkedIn post with the three tags and #BuildwithGemini, and the updated deck.

### P9. Future scope and second language

What comes after the prototype, in rough order and with effort. The first build is order completion in Hinglish; everything below is sequenced so the judged demo is never at risk.

### Near-term (inside the prototype window, if time)

- Second language: Kanglish or Manglish as a stretch, about 6 to 8 hours (the engineering steps are in the build plan). Adds a scored language-coverage metric.
- Live machine ticker: a judge watches a machine stop mid-demo, about 2 hours.

### Pilot (after the hackathon, one or two factories)

| Item | What it adds | Rough effort |
| --- | --- | --- |
| Clip-on current sensors | real machine run-time, replacing the simulator | hardware plus about 1 week to integrate |
| Real telephony behind Agent Gateway | the supervisor's actual phone rings | about 1 week |
| Agent Identity and Model Armor | per-role access and prompt-attack protection | 3 to 4 days |
| Memory Bank | remembers factory terms and preferences | 2 to 3 days |
| Stock, labour and machine-health workflows | one engine, new tool sets, one at a time | 1 to 2 weeks each |

### Later (product)

- More languages along the manufacturing belt: Tamil-English, Gujarati-English, Marathi-English.
- BigQuery for cross-factory trends and benchmarking.
- Registration as a Gemini Enterprise app if the organisers expect it.
- A supervisor mobile app, so the call is a push notification rather than a browser tab.

Keep demo claims to what runs: everything in the pilot and later lists is labelled future, never shown as built.

### P8. Sources

- [Bidirectional streaming on Agent Runtime](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/runtime/bidirectional-streaming) and the [Agent Engine version](https://cloud.google.com/agent-builder/agent-engine/bidirectional-streaming)
- [Agent and Model Evaluations GA](https://developers.googleblog.com/en/agent-and-model-evaluations-in-gemini-enterprise-agent-platform-are-now-ga/) and [metrics reference](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/manage-metrics)
- [Register ADK agents with Gemini Enterprise](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)

These come from documentation excerpts. Test each platform feature in Phase 0 before you promise it.

## The demo interface: the wow factor

The shared link opens to one screen: a live factory console that answers a spoken question in seconds and shows its reasoning as it works. The goal is that a judge understands the product in the first ten seconds, before anyone narrates it. Judges liked the verification concept, so the interface makes the checking visible rather than hiding it behind a chat bubble.

### Design principles

- One screen, no setup. The link opens straight into the owner console with a factory already seeded; judges get a read-only guest mode through a demo token in the URL, so there is no login wall.
- Show the thinking, not just the answer. The three evidence checks and the trust grade are the hero of the screen.
- Operational, not chatbot. A calm dark console that reads as an industrial dashboard: one accent colour, large tabular numbers, generous spacing.
- Every number is traceable. Clicking any figure opens the source row it came from, so nothing on screen looks invented.

### Design system

- Layout: 12-column grid, max width 1200px. Left rail for the factory and its machines, centre for the conversation and evidence, right rail for the action timeline.
- Colour: light console with a dark sidebar. Sidebar #0E1722, surface #FFFFFF, subtle surface #F8FAFC, border #E3E8EF, ink #0F172A, muted #64748B, accent blue #1A73E8. Grades: Confirmed #137333, Consistent #B45309, Conflict #B42318, Unknown #475569. Grade colours are used only for grades; workflow status uses outline pills. The verdict band is the one bold element on the case page. Mint (#7BF2B0) appears only in the logo's verified tick.
- Type: Google Sans or Inter, with a tabular-figure font for counts so numbers line up; the headline result sits at 40 to 56px.
- Motif: the trust-grade pill, repeated everywhere a claim appears.
- Motion: evidence cards fade and slide in as each tool returns; the grade pill stamps in; a thin latency bar fills left to right. All transitions under 400ms, and disabled under prefers-reduced-motion.

### The four screens

| Screen | What the judge sees | Key components | State source |
| --- | --- | --- | --- |
| Owner console (home) | A mic button, the question appearing as it is spoken, and three evidence cards resolving into one graded answer | Waveform, live transcript line, evidence cards, grade pill, latency meter | WebSocket events from the agent |
| Live verification panel | Reported count vs machine-time limit vs material limit, side by side, each turning green, amber or red | Three stat cards and a one-line why | verify() result |
| Supervisor call | A ringing card, then a live transcript with the corrected number captured and re-checked | Call status, hold-to-talk, transcript, correction-applied badge | Second live session |
| Approval and action timeline | The plan read back, Approve or Change, then each action ticking in with an undo window | Plan card, two buttons, action list, audit link | Actions and audit log |

### The five wow moments

1. Speak and watch it think. The spoken question appears as text and the evidence cards stream in one at a time with their source, instead of a loading spinner.
2. The grade stamp. The answer lands as a coloured pill, so a Conflict shows in red with the exact numbers that clash and the verification claim is unmistakable.
3. The call-back. Pakka places a call to the supervisor on screen, speaks the floor language, takes the correction, and re-runs the check live.
4. The latency counter. A visible time to first audio (target 1 to 2 seconds) so the real-time claim is measured, not asserted.
5. The audit trail. Every action and approval writes a visible line; clicking any number opens the record behind it.

### How the UI is built

- Stack: React with Vite and TypeScript, Tailwind for styling, the Web Audio API for microphone capture and playback, one WebSocket to the Cloud Run gateway, and Framer Motion for transitions. All of it is static-hostable and sits cleanly on the Google stack.
- Thin by design: the UI never calculates. It only renders the events the gateway emits (transcript, tool\_start, evidence, grade, plan, action, latency). This keeps the code-does-the-arithmetic rule visible and the interface simple.
- Judge access: a static build on Firebase Hosting with a demo link, a pre-seeded factory, a guest (read-only) mode, and a Reset demo button so a judge cannot break the data.
- Responsive: the owner console is the default on a phone, with the two rails stacking below; it also runs full-width on a laptop.
- Reliability in front of judges: captions on all audio, full keyboard operation, and a Replay last run mode that plays a recorded session if live audio fails during judging.
- Effort: about 14 to 18 hours for a polished single-factory console. Scaffold 2h, console and waveform 4h, evidence and grade 3h, supervisor screen 3h, timeline and audit 2h, motion, polish and responsive 3h. The three phone mockups already in the deck are the visual reference.

## Build detail for the remaining pieces

These are the parts the schedule names but does not spell out. Each is small on its own; writing them down here means none is forgotten in the rush.

### Data model and seed

One database, seeded from a single script so the demo is repeatable. Firestore or SQLite for the prototype; Cloud SQL is named as pilot.

| Table | Fields | Purpose |
| --- | --- | --- |
| orders | id, customer, part, qty\_due, due\_date, dispatched | the order being asked about |
| machines | id, cavities, cycle\_s, part\_weight\_g | the capacity limits |
| runs | id, machine\_id, start, end, shift | run-time evidence |
| material | id, batch, kg\_issued, scrap\_pct | material-limit evidence |
| claims | id, source, qty\_reported, at | what people said |
| actions | id, type, payload, status, unique\_key, created\_at | side effects |
| audit | id, actor, event, ref, at | append-only log |

Seed with the deck's demo numbers (10,000 caps due Friday, Machine 3 at four cavities and a 30-second cycle, 75kg issued, register says 6,200) so the Conflict case fires on the first run. Reset re-runs the seed. Effort about 2 hours.

### Machine signal simulator

- A small service, or a seeded runs table with a ticker, that emits run-time events per machine: machine\_id, minutes\_run, state (running, idle or slow). For the demo the runs are pre-seeded; an optional 60-second live ticker lets a judge watch a machine stop.
- The clip-on current sensor stays a pilot item. The simulator emits the same event shape, so nothing downstream changes when a real sensor replaces it.
- Effort about 3 hours.

### Supervisor call transport (no telephony)

- The call is a second browser session, not a phone line. When verify() returns Conflict or Unknown, the agent opens a supervisor session and the supervisor screen rings.
- Transport is the same WebSocket gateway with a second room id; owner and supervisor share one case id, so the correction flows back and the check re-runs.
- A number that actually rings is a pilot item behind Agent Gateway. Say so; do not claim it in the demo.
- Effort about 3 hours on top of the owner path.

### Audit log and transaction safety

- Every side effect carries a unique key (case id plus action type), so a repeated request writes once; a duplicate is surfaced, not re-run.
- Flow is propose, read back, and on approval write the action and the audit line together. Undo flips the status and writes a reversing audit line within a short window.
- The audit table is append-only; the UI's audit link reads it directly.
- Effort about 3 hours, shared with the agent tools.

### Deploy and access control

- Gateway and agent on Cloud Run (the experimental streaming spike is already scheduled); the static UI on Firebase Hosting.
- Least-privilege IAM: the runtime service account reads the demo project only, and no owner keys sit in the client.
- A demo token in the link grants read-only guest access; a Reset demo endpoint re-seeds the data.
- Secrets live in Secret Manager, not in code.
- Effort about 4 hours, including a buffer for the streaming spike.

### Proof pack for the video

- While building, capture a latency reading, a Conflict screen with its numbers, the call transcript with a correction, the action timeline with an undo, and one Agent Evaluation run with a failed case opened.
- Store these as timestamped screenshots and a short screen recording. They back the 1-to-2-minute demo video and the social post.
- Effort about 2 hours, done alongside testing.

### Evaluation harness

- The 20 cases run two ways: engine cases as fast unit tests on verify(); voice cases replayed through the live agent five times each.
- Wire the case set to Google's Agent Evaluation service so a judge can open a failed case and read its trace. Evaluate the text path there and test voice with the noise replay, since the service is not confirmed to score live audio.
- Output one results table (case, expected, observed, pass) that drops straight into the deck.
- Effort about 6 hours, overlapping the 20-case and noisy-number work already planned.

## Second language in the build plan: Kanglish or Manglish

Hinglish already satisfies the code-switching requirement, so a second language is a stretch item, not a dependency. If time allows, adding Kanglish (Kannada and English) or Manglish (Malayalam and English) widens language coverage, which is a scored metric, and makes the demo feel regional. Pick the one you have native speakers for.

### What actually changes

Most of the system is language-agnostic because the arithmetic lives in code. The work is in three places:

1. Prompt and voice config. Add the language to the agent's system instruction and let the Live model accept and speak it. Gemini Live handles several Indian languages, so this is configuration and testing, not a new model.
2. Number capture. Numbers are the real risk: speakers mix English digits with native words. Add a small normaliser that maps spoken number words in the chosen language to integers, and keep the read-back so the agent confirms every figure.
3. Floor phrases. Translate the handful of fixed prompts the supervisor hears (how many did Machine 4 make, is that seven hundred) so the call sounds natural.

### Data and testing

- Collect 10 utterances from 1 to 2 native speakers: counts, a correction, and one code-switched sentence, matching the Hinglish set.
- Add them as a second-language block to the noise replay harness at the same four noise levels, and report number accuracy next to Hinglish.
- Add one case to the 20-case suite, or extend case 19, as a Kanglish or Manglish code-switch.

### Effort and placement

- About 6 to 8 hours: config 1h, number normaliser 2h, floor phrases 1h, recording and running the 10-utterance test 2 to 3h.
- Placement: a stretch item, started only after the single-language demo is solid and the 20 cases pass. It must not threaten the main build.
- Choose by speaker access: Manglish if your contacts are in Kerala, Kanglish if in Karnataka. Record real speakers, not synthesised audio, or the noise test means little.

### How it shows in the demo

A short second clip, 20 to 30 seconds: the owner or supervisor speaks the second language, Pakka captures the number, reads it back, and the check runs. The main Hinglish flow stays the spine of the demo.
