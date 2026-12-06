import { useEffect, useRef } from "react";
import { Icon, Logo } from "../icons";
import "../intro.css";

const WAVE = Array.from({ length: 72 }, (_, index) => {
  const x = index / 71;
  const envelope = 0.25 + 0.75 * Math.sin(x * Math.PI) ** 1.4;
  const height = Math.round(14 + envelope * (34 + ((index * 37) % 29) * 1.3));
  return { height, index };
});

function Arrow() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 12h14M13 6l6 6-6 6" />
    </svg>
  );
}

function Mark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" rx="16" fill="url(#intro-g)" />
      <rect width="64" height="64" rx="16" fill="url(#intro-h)" />
      <g fill="none" strokeLinecap="round">
        <g stroke="#fff" strokeWidth="5" strokeOpacity=".95">
          <line className="b1" x1="12.5" y1="27" x2="12.5" y2="37" />
          <line className="b2" x1="20.5" y1="20" x2="20.5" y2="44" />
          <line className="b3" x1="28.5" y1="25" x2="28.5" y2="39" />
        </g>
        <path className="ck" d="M34.5 33 L40.5 39 L52 24" stroke="#7BF2B0" strokeWidth="6" strokeLinejoin="round" />
      </g>
    </svg>
  );
}

export function IntroPage() {
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let timers: number[] = [];
    let observer: IntersectionObserver | null = null;
    const query = (selector: string) => root.querySelector(selector) as HTMLElement | null;
    const queryAll = (selector: string) => [...root.querySelectorAll(selector)] as HTMLElement[];
    const clearTimers = () => {
      timers.forEach((id) => window.clearTimeout(id));
      timers = [];
    };
    const later = (ms: number, run: () => void) => {
      timers.push(window.setTimeout(run, ms));
    };

    const reset = () => {
      queryAll(".in-msg, .in-call, .in-er").forEach((node) => node.classList.remove("show"));
      query(".in-tot")?.classList.remove("show");
      const ok = query(".in-stack .ok") as HTMLElement | null;
      const bad = query(".in-stack .bad") as HTMLElement | null;
      if (ok) ok.style.width = "0";
      if (bad) bad.style.width = "0";
      const pill = query("#inPill");
      if (pill) {
        pill.className = "in-pill";
        pill.textContent = "Waiting";
      }
    };
    const finish = () => {
      queryAll(".in-msg, .in-call, .in-er").forEach((node) => node.classList.add("show"));
      query(".in-tot")?.classList.add("show");
      const ok = query(".in-stack .ok") as HTMLElement | null;
      const bad = query(".in-stack .bad") as HTMLElement | null;
      if (ok) ok.style.width = "96.45%";
      if (bad) bad.style.width = "3.55%";
      const pill = query("#inPill");
      if (pill) {
        pill.className = "in-pill bad";
        pill.textContent = "Conflict · 220 unsupported";
      }
    };
    const play = () => {
      clearTimers();
      reset();
      if (reduced) {
        finish();
        return;
      }
      const messages = queryAll(".in-msg");
      const call = query(".in-call");
      const rows = queryAll(".in-er");
      const pill = query("#inPill");
      later(500, () => messages[0]?.classList.add("show"));
      later(1500, () => {
        messages[1]?.classList.add("show");
        if (pill) pill.textContent = "Checking…";
      });
      later(2300, () => rows[0]?.classList.add("show"));
      later(2900, () => rows[2]?.classList.add("show"));
      later(3600, () => {
        if (pill) {
          pill.className = "in-pill bad";
          pill.textContent = "Conflict";
        }
        call?.classList.add("show");
      });
      later(4400, () => messages[2]?.classList.add("show"));
      later(5800, () => messages[3]?.classList.add("show"));
      later(6900, () => messages[4]?.classList.add("show"));
      later(7700, () => messages[5]?.classList.add("show"));
      later(8200, () => rows[1]?.classList.add("show"));
      later(9000, () => {
        query(".in-tot")?.classList.add("show");
        const ok = query(".in-stack .ok") as HTMLElement | null;
        const bad = query(".in-stack .bad") as HTMLElement | null;
        if (ok) ok.style.width = "96.45%";
        if (bad) bad.style.width = "3.55%";
        if (pill) pill.textContent = "Conflict · 220 unsupported";
      });
      later(15500, play);
    };
    const countUp = (element: HTMLElement) => {
      const target = Number(element.dataset.count);
      if (reduced || target === 0) {
        element.textContent = String(target);
        return;
      }
      let started = 0;
      const frame = (now: number) => {
        if (!started) started = now;
        const progress = Math.min(1, (now - started) / 1100);
        element.textContent = String(Math.round(target * (1 - (1 - progress) ** 3)));
        if (progress < 1) requestAnimationFrame(frame);
      };
      element.textContent = "0";
      requestAnimationFrame(frame);
    };
    const reveal = () => {
      const items = queryAll(".rv, .in-flow");
      if (!("IntersectionObserver" in window) || reduced) {
        items.forEach((item) => item.classList.add("show"));
        queryAll("[data-count]").forEach(countUp);
        return;
      }
      observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("show");
          observer?.unobserve(entry.target);
          entry.target.querySelectorAll("[data-count]").forEach((node) => countUp(node as HTMLElement));
        });
      }, { threshold: 0.15 });
      items.forEach((item) => {
        item.classList.remove("show");
        observer?.observe(item);
      });
    };

    const onClick = (event: MouseEvent) => {
      const target = event.target as HTMLElement;
      const scroll = target.closest("[data-scroll]") as HTMLElement | null;
      if (scroll) {
        event.preventDefault();
        document.getElementById(scroll.dataset.scroll || "")?.scrollIntoView({
          behavior: reduced ? "auto" : "smooth",
          block: "start",
        });
      }
      if (target.id === "inReplay") play();
    };
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if ((event.key === "Enter" || event.key === " ") && target.matches("[data-scroll][role=button]")) {
        event.preventDefault();
        target.click();
      }
    };
    const hero = query("#inHero");
    const onMove = (event: PointerEvent) => {
      if (!hero) return;
      const box = hero.getBoundingClientRect();
      hero.style.setProperty("--mx", `${event.clientX - box.left}px`);
      hero.style.setProperty("--my", `${event.clientY - box.top}px`);
    };

    root.addEventListener("click", onClick);
    root.addEventListener("keydown", onKey);
    hero?.addEventListener("pointermove", onMove);
    reveal();
    play();
    return () => {
      clearTimers();
      observer?.disconnect();
      root.removeEventListener("click", onClick);
      root.removeEventListener("keydown", onKey);
      hero?.removeEventListener("pointermove", onMove);
    };
  }, []);

  return (
    <div id="intro" ref={rootRef}>
      <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden="true">
        <defs>
          <linearGradient id="intro-g" x1="6" y1="4" x2="58" y2="62" gradientUnits="userSpaceOnUse">
            <stop offset="0" stopColor="#5E9CFF" />
            <stop offset=".55" stopColor="#1A63E6" />
            <stop offset="1" stopColor="#0B2E73" />
          </linearGradient>
          <radialGradient id="intro-h" cx="0.25" cy="0.15" r="0.8">
            <stop offset="0" stopColor="#fff" stopOpacity=".28" />
            <stop offset="1" stopColor="#fff" stopOpacity="0" />
          </radialGradient>
        </defs>
      </svg>

      <div className="in-hero" id="inHero">
        <div className="in-scan" aria-hidden="true" />
        <div className="in-nav">
          <a className="lg" href="#/" aria-label="Pakka"><Logo /></a>
          <div className="links" role="navigation" aria-label="Intro sections">
            <a href="#in-how" data-scroll="in-how">How it works</a>
            <a href="#in-grades" data-scroll="in-grades">Trust grades</a>
            <a href="#in-trust" data-scroll="in-trust">Safeguards</a>
            <a href="#in-google" data-scroll="in-google">Google stack</a>
          </div>
          <a className="in-btn sm" href="#/command">View the app <Arrow /></a>
        </div>
        <div className="in-mark">
          <span className="in-ring" />
          <span className="in-ring" />
          <span className="in-ring" />
          <Mark className="big anim" />
        </div>
        <div className="in-eyebrow">Voice-driven agentic workflow automation · Build with Gemini</div>
        <h1>Pakka</h1>
        <p className="in-tag">Verified by <b>voice</b>.</p>
        <p className="in-sub">A voice agent for factory owners. It checks what the shop floor tells you against what the machines and material could actually have produced, and calls the supervisor when the numbers do not add up.</p>
        <div className="in-cta">
          <a className="in-btn pulse" href="#/command">View the app <Arrow /></a>
          <a className="in-ghost" href="#in-live" data-scroll="in-live" role="button" tabIndex={0}>Watch it verify a claim</a>
        </div>
        <span className="in-meaning"><b>pakka</b> (पक्का) means certain, settled, done properly.</span>
        <div className="in-wave" aria-hidden="true">
          {WAVE.map((bar) => <i key={bar.index} style={{ ["--h" as string]: `${bar.height}px`, ["--k" as string]: bar.index }} />)}
        </div>
      </div>

      <section className="in-live" id="in-live" aria-label="Live preview of one verification">
        <div className="in-card">
          <div className="in-card-h">
            <span className="in-led" />
            Live preview
            <small>Gupta ji · 10,000 PET caps · due Friday</small>
            <span className="sp" />
            <span className="in-chip">Scripted preview</span>
          </div>
          <div className="in-card-b">
            <div className="in-tx" aria-label="Conversation">
              <div className="in-msg o"><small>Owner</small>Gupta ji ke 10,000 cap Friday jayenge?</div>
              <div className="in-msg a"><small>Pakka</small>Check kar raha hoon. Run log, material aur register dekhta hoon.</div>
              <div className="in-call">Conflict found · calling the supervisor</div>
              <div className="in-msg a"><small>Pakka</small>Machine 3 se 5,280 se zyada nahi ban sakte. Baaki kahan bane?</div>
              <div className="in-msg s"><small>Ramesh · supervisor</small>900 machine 4 pe… nahi, 700.</div>
              <div className="in-msg a"><small>Pakka</small>700, saat sau, sahi?</div>
              <div className="in-msg s"><small>Ramesh · supervisor</small>Haan.</div>
            </div>
            <div className="in-ev" aria-label="Evidence">
              <h3>Evidence, checked in code</h3>
              <div className="in-er"><span className="ic"><Icon name="clock" /></span><div><b>Run log · Machine 3</b><span className="d">660 min × 60 ÷ 30 s × 4 cavities</span></div><span className="v">5,280</span></div>
              <div className="in-er"><span className="ic"><Icon name="phone" /></span><div><b>Supervisor · Machine 4</b><span className="d">900 corrected to 700, read back</span></div><span className="v">700</span></div>
              <div className="in-er"><span className="ic"><Icon name="flask" /></span><div><b>Issue slip · material</b><span className="d">75 kg ÷ 12.48 g per piece</span></div><span className="v">6,009</span></div>
              <div className="in-tot">
                <div className="in-stack"><i className="ok" /><i className="bad" /></div>
                <div className="in-leg"><span><b>5,980</b> supported</span><span><b>220</b> unsupported</span><span>Register: <b>6,200</b></span></div>
              </div>
              <div className="in-grade">Grade <span className="in-pill" id="inPill">Waiting</span></div>
            </div>
          </div>
          <div className="in-note">
            <span>This card replays the Friday case. Open the console to run the same check through the engine.</span>
            <button type="button" id="inReplay">Replay</button>
          </div>
        </div>
      </section>

      <div className="wrap">
        <div className="in-stats" id="inStats">
          <div className="in-stat rv"><div className="n"><span data-count="20">20</span></div><p>verification cases in the suite, engine and text path measured on this machine</p></div>
          <div className="in-stat rv d1"><div className="n"><span data-count="4">4</span></div><p>trust grades on every claim: confirmed, consistent, conflict, unknown</p></div>
          <div className="in-stat rv d2"><div className="n"><span data-count="0">0</span></div><p>actions written unless the owner approves</p></div>
          <div className="in-stat rv d3"><div className="n"><span data-count="5">5</span><em> min</em></div><p>undo window after every executed action</p></div>
        </div>

        <section className="in-sec" id="in-how">
          <h2 className="kick rv">How it works</h2>
          <h2 className="head rv d1">From a question to an approved plan, in five steps.</h2>
          <p className="lead rv d2">The owner talks. Pakka does the checking, and only acts once it has been told yes.</p>
          <div className="in-flow rv" id="inFlow">
            <div className="in-step"><span className="no">1</span><span className="ic"><Icon name="mic" /></span><h3>Ask</h3><p>The owner asks in Hinglish: will this order ship on Friday?</p></div>
            <div className="in-step"><span className="no">2</span><span className="ic"><Icon name="flask" /></span><h3>Verify</h3><p>Code checks the claim against run time, capacity and material, machine by machine.</p></div>
            <div className="in-step"><span className="no">3</span><span className="ic"><Icon name="phone" /></span><h3>Resolve</h3><p>On a conflict it calls the supervisor and reads every number back.</p></div>
            <div className="in-step"><span className="no">4</span><span className="ic"><Icon name="check" /></span><h3>Approve</h3><p>The owner reviews a recovery plan and approves, edits or rejects it.</p></div>
            <div className="in-step"><span className="no">5</span><span className="ic"><Icon name="log" /></span><h3>Execute</h3><p>Each action runs once, lands in the audit log, and can be undone.</p></div>
          </div>
        </section>

        <section className="in-sec" id="in-grades">
          <h2 className="kick rv">Trust grades</h2>
          <h2 className="head rv d1">Every answer is graded. “I don't know” is a valid grade.</h2>
          <div className="in-grades">
            <div className="in-g rv" style={{ ["--c" as string]: "#137333", ["--b" as string]: "#E6F4EA" }}><span className="t"><i />Confirmed</span><p>Independent evidence agrees with the claim.</p><q>Run log supports 5,280 and the register says 5,200.</q></div>
            <div className="in-g rv d1" style={{ ["--c" as string]: "#B45309", ["--b" as string]: "#FEF3C7" }}><span className="t"><i />Consistent</span><p>Physically possible, but nothing independent proves it.</p><q>Plausible output, no counter on the machine.</q></div>
            <div className="in-g rv d2" style={{ ["--c" as string]: "#B42318", ["--b" as string]: "#FEE4E2" }}><span className="t"><i />Conflict</span><p>The evidence contradicts the claim. Pakka calls back.</p><q>Register says 6,200, Machine 3 can make 5,280.</q></div>
            <div className="in-g rv d3" style={{ ["--c" as string]: "#475569", ["--b" as string]: "#EEF2F6" }}><span className="t"><i />Unknown</span><p>There is no evidence to check against. Pakka says so and never guesses.</p><q>No run log for that shift.</q></div>
          </div>
        </section>

        <section className="in-sec" id="in-trust">
          <h2 className="kick rv">Safeguards</h2>
          <h2 className="head rv d1">The model talks. Code counts. The owner decides.</h2>
          <div className="in-split">
            <ul className="in-list rv">
              <li><i><Icon name="check" /></i><div><b>Arithmetic runs in code</b><span>The model never does the sums, so a number cannot be talked into being right.</span></div></li>
              <li><i><Icon name="check" /></i><div><b>Read-back before saving</b><span>A number is stored only after the speaker confirms it, which matters in a noisy workshop.</span></div></li>
              <li><i><Icon name="check" /></i><div><b>Only the owner approves</b><span>Role checks sit in the backend, not in the prompt.</span></div></li>
              <li><i><Icon name="check" /></i><div><b>Once, with undo, on the record</b><span>Unique action keys stop double runs. An append-only audit log keeps every answer and action.</span></div></li>
            </ul>
            <div className="in-code rv d1" aria-label="Verification formulas">
              <div className="hd"><i /><i /><i /></div>
              <span className="c"># machine capacity, never pooled across machines</span><br />
              <span className="k">minutes</span> × 60 ÷ <span className="k">cycle_s</span> × <span className="k">cavities</span><br />
              660 × 60 ÷ 30 × 4 = <span className="r">5,280</span><br /><br />
              <span className="c"># material capacity, with scrap allowance</span><br />
              <span className="k">kg</span> × 1000 ÷ (<span className="k">part_g</span> × 1.04)<br />
              75,000 ÷ 12.48 = <span className="r">6,009</span><br /><br />
              <span className="c"># claim 6,200 against 5,980 supported</span><br />
              6,200 − 5,980 = <span className="r">220 unsupported</span>
            </div>
          </div>
        </section>

        <section className="in-sec" id="in-google">
          <h2 className="kick rv">Built on the Google stack</h2>
          <h2 className="head rv d1">Gemini listens and speaks. The rest of the stack keeps it honest.</h2>
          <div className="in-stack-g">
            <div className="in-t rv"><span className="lt">G</span><div><b>Gemini Live API</b><span>Real-time voice in Hinglish, with barge-in</span></div></div>
            <div className="in-t rv d1"><span className="lt">A</span><div><b>Agent Development Kit</b><span>Agent, tools and the approval flow</span></div></div>
            <div className="in-t rv d2"><span className="lt">R</span><div><b>Cloud Run</b><span>Streaming gateway and verification API</span></div></div>
            <div className="in-t rv"><span className="lt">F</span><div><b>Firestore</b><span>Not used. Each guest factory stays in memory</span></div></div>
            <div className="in-t rv d1"><span className="lt">H</span><div><b>Firebase Hosting</b><span>Not used. Cloud Run serves this console</span></div></div>
            <div className="in-t rv d2"><span className="lt">E</span><div><b>Agent evaluation</b><span>The 20-case suite, scored on every change</span></div></div>
          </div>
          <p className="in-foot-note rv">Cloud Run in asia-south1 serves this console and the verification API. A spoken hello on gemini-3.8-live returned audio, so Push to talk can open a live session. Guest factories stay in memory on that service.</p>
          <div className="in-lang rv"><span className="on">Hinglish · first language</span><span>Kanglish · planned</span><span>Manglish · planned</span></div>
        </section>
      </div>

      <section className="in-end">
        <Mark className="mini anim" />
        <h2 className="rv">See one case, start to finish.</h2>
        <p className="s rv d1">Open the console, run the Gupta ji case, and approve a recovery plan.</p>
        <a className="in-btn rv d2" href="#/command">View the app <Arrow /></a>
        <footer><span>Pakka · Verified by voice</span><span>Prototype for the Build with Gemini hackathon · Jithu John Jacob</span></footer>
      </section>
    </div>
  );
}
