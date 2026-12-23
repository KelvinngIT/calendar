import streamlit as st
import json
import os
import random
import string
from datetime import datetime, timedelta, date
from pathlib import Path

# ======================
# Config & Paths
# ======================
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Calendar – Annual Records & Holidays",
    page_icon="📅",
    layout="wide"
)

# ======================
# Helper functions
# ======================
def get_user_file(email: str) -> Path:
    safe = email.lower().replace("@", "_at_").replace(".", "_")
    return DATA_DIR / f"{safe}.json"

def load_records(email: str) -> list:
    file = get_user_file(email)
    if file.exists():
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_records(email: str, records: list):
    file = get_user_file(email)
    with open(file, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

def generate_code(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))

def uid() -> str:
    return datetime.now().strftime("%Y%m%d%H%M%S") + str(random.randint(100, 999))

# ======================
# Session State Init
# ======================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "email" not in st.session_state:
    st.session_state.email = None
if "verification_code" not in st.session_state:
    st.session_state.verification_code = None
if "code_sent" not in st.session_state:
    st.session_state.code_sent = False
if "current_date" not in st.session_state:
    st.session_state.current_date = date.today()
if "view" not in st.session_state:
    st.session_state.view = "Month"

# ======================
# LOGIN PAGE
# ======================
def login_page():
    st.title("🔐 Login to Calendar")
    st.write("Enter your email and the verification code to continue.")

    email = st.text_input("Email", placeholder="you@example.com", key="login_email")

    col1, col2 = st.columns([1, 1])

    with col1:
        if st.button("Send Verification Code", use_container_width=True):
            if not email or "@" not in email:
                st.error("Please enter a valid email address.")
            else:
                code = generate_code()
                st.session_state.verification_code = code
                st.session_state.code_sent = True
                st.session_state.temp_email = email.lower().strip()

                # Demo: show the code on screen
                st.success(f"Verification code sent! (Demo code: **{code}**)")
                st.info("In a real system this code would be emailed to you.")

    with col2:
        if st.session_state.code_sent:
            code_input = st.text_input("Enter 6-digit code", max_chars=6, key="code_input")
            if st.button("Verify & Login", type="primary", use_container_width=True):
                if code_input == st.session_state.verification_code:
                    st.session_state.logged_in = True
                    st.session_state.email = st.session_state.temp_email
                    st.session_state.code_sent = False
                    st.session_state.verification_code = None
                    st.rerun()
                else:
                    st.error("Incorrect code. Please try again.")

    st.markdown("---")
    st.caption("Demo mode: the verification code is shown on screen. Replace with real email sending for production.")

# ======================
# CALENDAR HELPERS
# ======================
def get_month_matrix(year: int, month: int):
    """
    Return a list of weeks.
    Week starts on Sunday (first column) and ends on Saturday (last column).
    """
    first = date(year, month, 1)
    # Sunday = 6 in Python's weekday(), so we calculate offset to previous Sunday
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    
    weeks = []
    current = start
    for _ in range(6):
        week = []
        for _ in range(7):
            week.append(current)
            current += timedelta(days=1)
        weeks.append(week)
        # Stop if we have gone past the current month
        if current.month != month and current.day > 7:
            break
    return weeks

def render_month_view(records: list, current: date):
    year, month = current.year, current.month
    st.subheader(current.strftime("%B %Y"))

    # Navigation
    c1, c2, c3, c4 = st.columns([1, 1, 1, 5])
    with c1:
        if st.button("◀ Prev"):
            if month == 1:
                st.session_state.current_date = date(year - 1, 12, 1)
            else:
                st.session_state.current_date = date(year, month - 1, 1)
            st.rerun()
    with c2:
        if st.button("Today"):
            st.session_state.current_date = date.today()
            st.rerun()
    with c3:
        if st.button("Next ▶"):
            if month == 12:
                st.session_state.current_date = date(year + 1, 1, 1)
            else:
                st.session_state.current_date = date(year, month + 1, 1)
            st.rerun()

    weeks = get_month_matrix(year, month)
    
    # Header: Sunday → Saturday
    days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    header_cols = st.columns(7)
    for i, day in enumerate(days):
        # Make Sunday header also red
        if day == "Sun":
            header_cols[i].markdown(f"<b style='color:#ef4444'>{day}</b>", unsafe_allow_html=True)
        else:
            header_cols[i].markdown(f"**{day}**")

    # Body
    for week in weeks:
        cols = st.columns(7)
        for i, d in enumerate(week):
            with cols[i]:
                is_current_month = d.month == month
                is_today = d == date.today()
                is_sunday = d.weekday() == 6          # Sunday

                style = ""
                if is_today:
                    style = "background-color:#dbeafe;border-radius:6px;padding:4px;"
                elif not is_current_month:
                    style = "opacity:0.4;"

                # Date number color
                if is_sunday:
                    date_html = f"<b style='color:#ef4444'>{d.day}</b>"
                else:
                    date_html = f"<b>{d.day}</b>"

                st.markdown(f"<div style='{style}'>{date_html}</div>", unsafe_allow_html=True)

                day_records = [r for r in records if r["date"] == d.isoformat()]

                for r in day_records[:3]:
                    color = "#ef4444" if r["type"] == "holiday" else "#10b981"
                    st.markdown(
                        f"<div style='background:{color};color:white;font-size:0.7rem;"
                        f"padding:1px 4px;border-radius:4px;margin:1px 0;'>{r['title']}</div>",
                        unsafe_allow_html=True
                    )
                if len(day_records) > 3:
                    st.caption(f"+{len(day_records)-3} more")

def render_week_view(records: list, current: date):
    # Find the Sunday of the current week
    # weekday(): Mon=0 ... Sun=6  →  go back to previous Sunday
    sunday = current - timedelta(days=(current.weekday() + 1) % 7)
    saturday = sunday + timedelta(days=6)

    st.subheader(f"Week: {sunday.strftime('%b %d')} – {saturday.strftime('%b %d, %Y')}")

    c1, c2, c3, _ = st.columns([1, 1, 1, 5])
    with c1:
        if st.button("◀ Prev Week"):
            st.session_state.current_date = current - timedelta(days=7)
            st.rerun()
    with c2:
        if st.button("This Week"):
            st.session_state.current_date = date.today()
            st.rerun()
    with c3:
        if st.button("Next Week ▶"):
            st.session_state.current_date = current + timedelta(days=7)
            st.rerun()

    days = [sunday + timedelta(days=i) for i in range(7)]

    cols = st.columns(7)
    for i, d in enumerate(days):
        with cols[i]:
            is_today = d == date.today()
            is_sunday = d.weekday() == 6
            bg = "background-color:#dbeafe;" if is_today else ""

            # Day name + date
            if is_sunday:
                label = f"<b style='color:#ef4444'>{d.strftime('%a %d')}</b>"
            else:
                label = f"<b>{d.strftime('%a %d')}</b>"

            st.markdown(f"<div style='{bg}padding:6px;border-radius:6px;'>{label}</div>",
                        unsafe_allow_html=True)

            day_records = [r for r in records if r["date"] == d.isoformat()]
            for r in day_records:
                color = "#ef4444" if r["type"] == "holiday" else "#10b981"
                st.markdown(
                    f"<div style='background:{color};color:white;font-size:0.75rem;"
                    f"padding:3px 6px;border-radius:4px;margin:3px 0;'>{r['title']}</div>",
                    unsafe_allow_html=True
                )
                if r.get("notes"):
                    st.caption(r["notes"][:40])

def render_year_view(records: list, current: date):
    year = current.year
    st.subheader(str(year))

    c1, c2, c3, _ = st.columns([1, 1, 1, 5])
    with c1:
        if st.button("◀ Prev Year"):
            st.session_state.current_date = date(year - 1, 1, 1)
            st.rerun()
    with c2:
        if st.button("This Year"):
            st.session_state.current_date = date.today()
            st.rerun()
    with c3:
        if st.button("Next Year ▶"):
            st.session_state.current_date = date(year + 1, 1, 1)
            st.rerun()

    months = [date(year, m, 1) for m in range(1, 13)]

    for row in range(4):
        cols = st.columns(3)
        for col_idx in range(3):
            m_idx = row * 3 + col_idx
            m_date = months[m_idx]
            with cols[col_idx]:
                st.markdown(f"**{m_date.strftime('%B')}**")
                weeks = get_month_matrix(year, m_date.month)

                # Mini calendar text (Sunday first)
                mini_lines = []
                for week in weeks:
                    line_parts = []
                    for d in week:
                        if d.month != m_date.month:
                            line_parts.append("·")
                        else:
                            day_recs = [r for r in records if r["date"] == d.isoformat()]
                            if d.weekday() == 6:          # Sunday → mark specially
                                line_parts.append(f"[{d.day}]")
                            elif any(r["type"] == "holiday" for r in day_recs):
                                line_parts.append(f"**{d.day}**")
                            elif day_recs:
                                line_parts.append(f"*{d.day}*")
                            else:
                                line_parts.append(str(d.day))
                    mini_lines.append(" ".join(line_parts))
                st.code("\n".join(mini_lines), language=None)

# ======================
# MAIN APP (after login)
# ======================
def main_app():
    email = st.session_state.email
    records = load_records(email)

    # Sidebar
    with st.sidebar:
        st.write(f"👤 **{email}**")
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.email = None
            st.rerun()

        st.markdown("---")
        st.subheader("View")
        view = st.radio(
            "Calendar View",
            ["Month", "Week", "Year"],
            index=["Month", "Week", "Year"].index(st.session_state.view),
            label_visibility="collapsed"
        )
        st.session_state.view = view

        st.markdown("---")
        st.subheader("➕ Add Record")

        with st.form("add_record_form", clear_on_submit=True):
            r_type = st.selectbox(
                "Type",
                ["personal", "holiday"],
                format_func=lambda x: "Personal / Annual Record" if x == "personal" else "Public Holiday"
            )
            title = st.text_input("Title *")
            r_date = st.date_input("Date *", value=date.today())
            notes = st.text_area("Notes (optional)")
            submitted = st.form_submit_button("Save Record", type="primary")

            if submitted:
                if not title.strip():
                    st.error("Title is required.")
                else:
                    new_record = {
                        "id": uid(),
                        "type": r_type,
                        "title": title.strip(),
                        "date": r_date.isoformat(),
                        "notes": notes.strip()
                    }
                    records.append(new_record)
                    save_records(email, records)
                    st.success("Record saved!")
                    st.rerun()

    # Main area
    st.title("📅 My Calendar")

    if view == "Month":
        render_month_view(records, st.session_state.current_date)
    elif view == "Week":
        render_week_view(records, st.session_state.current_date)
    else:
        render_year_view(records, st.session_state.current_date)

    st.markdown("---")
    st.subheader("📋 All Records")

    filter_type = st.selectbox("Filter", ["All", "Personal", "Holidays"], key="filter")
    filtered = records
    if filter_type == "Personal":
        filtered = [r for r in records if r["type"] == "personal"]
    elif filter_type == "Holidays":
        filtered = [r for r in records if r["type"] == "holiday"]

    filtered = sorted(filtered, key=lambda x: x["date"])

    if not filtered:
        st.info("No records yet. Add one from the sidebar!")
    else:
        for r in filtered:
            col1, col2, col3 = st.columns([4, 1, 1])
            with col1:
                badge = "🔴 Holiday" if r["type"] == "holiday" else "🟢 Personal"
                st.markdown(f"**{r['title']}** {badge}  \n`{r['date']}`  \n{r.get('notes', '')}")
            with col2:
                if st.button("✏️ Edit", key=f"edit_{r['id']}"):
                    st.session_state.editing = r["id"]
            with col3:
                if st.button("🗑️ Del", key=f"del_{r['id']}"):
                    records = [x for x in records if x["id"] != r["id"]]
                    save_records(email, records)
                    st.rerun()

            # Inline edit form
            if st.session_state.get("editing") == r["id"]:
                with st.form(f"edit_form_{r['id']}"):
                    new_title = st.text_input("Title", value=r["title"])
                    new_type = st.selectbox(
                        "Type",
                        ["personal", "holiday"],
                        index=0 if r["type"] == "personal" else 1
                    )
                    new_date = st.date_input("Date", value=date.fromisoformat(r["date"]))
                    new_notes = st.text_area("Notes", value=r.get("notes", ""))
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.form_submit_button("Update"):
                            r["title"] = new_title.strip()
                            r["type"] = new_type
                            r["date"] = new_date.isoformat()
                            r["notes"] = new_notes.strip()
                            save_records(email, records)
                            st.session_state.editing = None
                            st.rerun()
                    with c2:
                        if st.form_submit_button("Cancel"):
                            st.session_state.editing = None
                            st.rerun()

# ======================
# App Entry
# ======================
if not st.session_state.logged_in:
    login_page()
else:
    main_app()
