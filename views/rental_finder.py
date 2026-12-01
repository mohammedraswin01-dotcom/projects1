"""AI Location & Commercial Shop Rental Finder."""
import os

import streamlit as st

from bizanalyzer import rentals as R
from bizanalyzer.llm import LLMError, provider_status, stream_chat
from bizanalyzer.prompts import RENTAL_PROMPT

st.title("📍 AI Location & Rental Finder")
st.caption("Tell us what you need — we'll point you to the right rental searches and the areas worth visiting.")

ss = st.session_state

with st.form("rental_form"):
    c1, c2, c3 = st.columns(3)
    city = c1.text_input("City *", placeholder="Coimbatore, Tamil Nadu")
    locality = c2.text_input("Locality / area (optional)", placeholder="RS Puram")
    btype = c3.selectbox("Business type *", R.BUSINESS_TYPES)
    custom = st.text_input("Your business (only if Custom business)")
    c4, c5, c6 = st.columns(3)
    min_rent = c4.number_input("Minimum rent / month (₹)", min_value=0, step=1000, value=10000)
    max_rent = c5.number_input("Maximum rent / month (₹) *", min_value=0, step=1000, value=25000)
    size = c6.text_input("Shop size (sq ft, optional)", placeholder="300–500")
    c7, c8, c9 = st.columns(3)
    prop = c7.selectbox("Property type", R.PROPERTY_TYPES)
    parking = c8.text_input("Parking (optional)", placeholder="2-wheeler parking")
    frontage = c9.text_input("Road frontage (optional)", placeholder="Main road facing")
    extra = st.text_area("Additional requirements (optional)", height=70)
    go = st.form_submit_button("🔎 Find rentals", type="primary")

if go:
    business = custom.strip() if btype == "Custom business" else btype
    err = R.validate(city, business, int(min_rent), int(max_rent))
    if err:
        st.error(err)
    else:
        ss.rental = dict(city=city, locality=locality, business=business, prop=prop, min_rent=int(min_rent),
                         max_rent=int(max_rent), size=size, parking=parking, frontage=frontage, extra=extra)
        ss.rental_advice = None

q = ss.get("rental")
if q:
    queries = R.search_queries(q["city"], q["locality"], q["business"], q["prop"], q["max_rent"], q["size"])

    st.subheader(f"Search these sites for {q['city']}")
    st.caption("“Search on site” opens a Google search limited to that website. Results are third-party pages — "
               "check each listing on the original site before contacting anyone.")
    cols = st.columns(3)
    for i, s in enumerate(R.RENTAL_SITES):
        with cols[i % 3].container(border=True):
            st.markdown(f"**{s['name']}**")
            st.caption(s["desc"])
            a, b = st.columns(2)
            a.link_button("Open Website", s["url"], use_container_width=True)
            b.link_button("Search on site", R.site_search_url(s["domain"], queries[0]), use_container_width=True)
    with cols[len(R.RENTAL_SITES) % 3].container(border=True):
        st.markdown("**Google Maps**")
        st.caption("See “To Let” shops and nearby businesses on the map.")
        st.link_button("Open map", R.maps_url(q["city"], q["locality"]), use_container_width=True)

    st.subheader("Ready-made searches")
    st.caption("Copy (icon at top-right of each box) and paste into any rental site's search box.")
    for t in queries:
        st.code(t, language=None)

    st.subheader("AI area advice")
    status = provider_status()
    available = [p for p, ok in status.items() if ok]
    if not available:
        st.info("Add an AI key to .env to get area suggestions.")
    else:
        provider = os.getenv("LLM_PROVIDER", available[0])
        provider = provider if status.get(provider) else available[0]
        if ss.get("rental_advice") is None:
            text = "\n".join(x for x in [
                f"Business: {q['business']}", f"City: {q['city']}",
                q["locality"] and f"Preferred locality: {q['locality']}", f"Property type: {q['prop']}",
                f"Monthly rent budget: ₹{q['min_rent']}–₹{q['max_rent']}", q["size"] and f"Size: {q['size']} sq ft",
                q["parking"] and f"Parking: {q['parking']}", q["frontage"] and f"Road frontage: {q['frontage']}",
                q["extra"] and f"Other: {q['extra']}",
            ] if x)
            try:
                with st.spinner("Thinking about the best areas…"):
                    ss.rental_advice = st.write_stream(stream_chat(provider, RENTAL_PROMPT, [{"role": "user", "content": text}]))
            except LLMError as e:
                st.error(str(e))
                ss.rental_advice = ""
        else:
            st.markdown(ss.rental_advice)
    st.caption("Rent levels are rough estimates. No live listings are shown — always verify on the original website.")
