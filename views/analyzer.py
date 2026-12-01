"""Business Analyzer page (original BizAnalyzer chat + financial model)."""
import os

import streamlit as st
from bizanalyzer import db, export, finance  # noqa: E402
from bizanalyzer.llm import LLMError, complete, provider_status, stream_chat  # noqa: E402
from bizanalyzer.prompts import EXTRACT_PROMPT, SYSTEM_PROMPT  # noqa: E402


EXAMPLES = [
    "I want to start a fast-food business in Coimbatore with ₹5 lakhs. Suggest model, location, menu, budget split, competitors, marketing, risks and expected profit.",
    "Cloud kitchen for healthy lunch boxes in Bengaluru, budget ₹8 lakhs.",
    "Home bakery side business, I have ₹1.5 lakhs and weekends free.",
    "Specialty coffee cart near colleges in Pune — is it viable?",
]

ss = st.session_state
ss.setdefault("thread_id", None)
ss.setdefault("pending", None)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 📈 BizAnalyzer\nYour AI co-founder")
    status = provider_status()
    available = [p for p, ok in status.items() if ok]
    default = os.getenv("LLM_PROVIDER", "openai")
    provider = st.selectbox(
        "AI provider",
        list(status.keys()),
        index=list(status.keys()).index(default) if default in status else 0,
        format_func=lambda p: f"{p} {'✅' if status[p] else '— no key'}",
    )
    if st.button("➕ New business idea", use_container_width=True):
        ss.thread_id = None
        st.rerun()
    st.markdown("#### Your ideas")
    threads = db.list_threads()
    if not threads:
        st.caption("No ideas yet.")
    for tid, title in threads:
        c1, c2 = st.columns([5, 1])
        if c1.button(title[:40], key=f"t_{tid}", use_container_width=True):
            ss.thread_id = tid
            st.rerun()
        if c2.button("🗑", key=f"d_{tid}"):
            db.delete_thread(tid)
            if ss.thread_id == tid:
                ss.thread_id = None
            st.rerun()

if not available:
    st.warning("No AI key found. Copy `.env.example` to `.env` and add at least one API key, then restart.")


def start(text: str):
    ss.thread_id = db.create_thread(text)
    ss.pending = text
    st.rerun()


# ---------- Welcome ----------
if ss.thread_id is None:
    st.markdown(
        "<div class='hero'><h1>Got a business idea?<br><span class='accent'>Let's make it a plan.</span></h1>"
        "<p>Tell me what you want to build, where, and your budget — casual is fine. I'll return a business model, "
        "investment split, competitors, marketing, risks and profit outlook.</p></div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 2].button(ex[:90] + ("…" if len(ex) > 90 else ""), key=f"ex{i}", use_container_width=True):
            start(ex)
    if prompt := st.chat_input("Describe your business idea…"):
        start(prompt)
    st.stop()

# ---------- Thread ----------
tid = ss.thread_id
messages = db.get_messages(tid)
tab_chat, tab_fin = st.tabs(["💬 Analysis", "📊 Financial model & export"])

with tab_chat:
    for m in messages:
        with st.chat_message(m["role"], avatar="🧑" if m["role"] == "user" else "📈"):
            st.markdown(m["content"])

    new_text = ss.pop("pending", None) or st.chat_input("Ask a follow-up — e.g. 'What if my budget is ₹3 lakhs?'")
    if new_text:
        db.add_message(tid, "user", new_text)
        messages.append({"role": "user", "content": new_text})
        with st.chat_message("user", avatar="🧑"):
            st.markdown(new_text)
        with st.chat_message("assistant", avatar="📈"):
            try:
                with st.spinner("Analysing your market, budget and numbers…"):
                    reply = st.write_stream(stream_chat(provider, SYSTEM_PROMPT, messages))
                db.add_message(tid, "assistant", reply)
                ss.pop(f"model_{tid}", None)
            except LLMError as e:
                st.error(str(e))

with tab_fin:
    messages = db.get_messages(tid)
    plan = next((m["content"] for m in reversed(messages) if m["role"] == "assistant"), None)
    if not plan:
        st.info("Get an analysis first, then build the financial model here.")
    else:
        if st.button("Build financial model from the plan", type="primary"):
            try:
                with st.spinner("Extracting numbers…"):
                    raw = complete(provider, EXTRACT_PROMPT, messages + [{"role": "user", "content": "Return the JSON now."}])
                ss[f"model_{tid}"] = finance.parse_model(raw)
                if not ss[f"model_{tid}"]:
                    st.error("Couldn't read numbers from the plan. Try again.")
            except LLMError as e:
                st.error(str(e))
        model = ss.get(f"model_{tid}")
        proj = None
        if model:
            cur = model.get("currency", "")
            proj = finance.projection(model)
            be = finance.break_even(proj)
            c = st.columns(4)
            c[0].metric("Budget", f"{cur}{model.get('budget', 0):,.0f}")
            for i, sc in enumerate(["conservative", "expected", "optimistic"]):
                c[i + 1].metric(f"Break-even ({sc})", f"{be.get(sc)} mo" if be.get(sc) else "> 24 mo")
            l, r = st.columns(2)
            with l:
                st.subheader("Investment allocation")
                fig = finance.allocation_chart(model)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
            with r:
                st.subheader("Cumulative cash, 24 months")
                st.plotly_chart(finance.cumulative_chart(proj, cur), use_container_width=True)
            st.caption("Assumes a 6-month ramp-up to the stated monthly revenue. Estimates only.")
        st.subheader("Export")
        title = next((t for i, t in db.list_threads() if i == tid), "Business plan")
        e1, e2 = st.columns(2)
        if export.HAS_REPORTLAB:
            e1.download_button("⬇ Download PDF", export.to_pdf(title, plan), "bizanalyzer-plan.pdf", "application/pdf", use_container_width=True)
        else:
            e1.button("⬇ Download PDF", disabled=True, use_container_width=True,
                      help="PDF export needs the 'reportlab' package. Run: pip install reportlab")
        e2.download_button("⬇ Download Excel", export.to_excel(model, proj, plan), "bizanalyzer-plan.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
