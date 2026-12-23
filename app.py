import streamlit as st
import json
import random
import string
import pandas as pd
from datetime import datetime, timedelta, date
from pathlib import Path

# ======================
# Config & Paths
# ======================
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Calendar – Annual Records, Holidays & Leave",
    page_icon="📅",
    layout="wide"
)

# ======================
# Helper functions
# ======================
def get_user_file(email: str) -> Path:
    safe = email.lower().replace("@", "_at_").replace(".", "_")
    return DATA_DIR / f"{safe}.json"

def load_data(email: str) -> dict:
    """Load both records and leave data."""
    file = get_user_file(email)
    if file.exists():
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure structure
            if "records" not in data:
                data = {"records": data, "leaves": []}
            if "leaves" not in data:
                data["leaves"] = []
            return data
    return {"records": [], "leaves": []}

def save_data(email: str, data: dict):
    file = get_user_file(email)
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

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
    st.caption("Demo mode: the verification code is shown on screen.")

# ======================
# CALENDAR HELPERS
# ======================
def get_month_matrix(year: int, month: int):
    """Week starts on Sunday → ends on Saturday."""
    first = date(year, month, 1)
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    
    weeks = []
    current = start
    for _ in range(6):
        week = [current + timedelta(days=i) for i in range(7)]
        weeks.append(week)
        current += timedelta(days=7)
        if current.month != month and current.day > 7:
            break
    return weeks

def render_month_view(records: list, leaves: list, current: date):
    year, month = current.year, current.month
    st.subheader(current.strftime("%B %Y"))

    # ---- Year & Month Selectors ----
    col_y, col_m, col_nav1, col_nav2, col_nav3 = st.columns([1.2, 1.5, 1, 1, 1])
    
    with col_y:
        years = list(range(date.today().year - 5, date.today().year + 6))
        selected_year = st.selectbox("Year", years, index=years.index(year), key="select_year")
    
    with col_m:
        months = list(range(1, 13))
        month_names = [date(2000, m, 1).strftime("%B") for m in months]
        selected_month = st.selectbox(
            "Month",
            months,
            format_func=lambda m: month_names[m-1],
            index=month-1,
            key="select_month"
        )
    
    # Apply selection
    if selected_year != year or selected_month != month:
        st.session_state.current_date = date(selected_year, selected_month, 1)
        st.rerun()

    with col_nav1:
        if st.button("◀ Prev"):
            new = date(year, month, 1) - timedelta(days=1)
            st.session_state.current_date = date(new.year, new.month, 1)
            st.rerun()
    with col_nav2:
        if st.button("Today"):
            st.session_state.current_date = date.today()
            st.rerun()
    with col_nav3:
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
                is_sunday = d.weekday() == 6

                style = ""
                if is_today:
                    style = "background-color:#dbeafe;border-radius:6px;padding:4px;"
                elif not is_current_month:
                    style = "opacity:0.4;"

                if is_sunday:
                    date_html = f"<b style='color:#ef4444'>{d.day}</b>"
                else:
                    date_html = f"<b>{d.day}</b>"

                st.markdown(f"<div style='{style}'>{date_html}</div>", unsafe_allow_html=True)

                # Personal / Holiday records
                day_records = [r for r in records if r["date"] == d.isoformat()]
                for r in day_records[:2]:
                    color = "#ef4444" if r["type"] == "holiday" else "#10b981"
                    st.markdown(
                        f"<div style='background:{color};color:white;font-size:0.68rem;"
                        f"padding:1px 4px;border-radius:4px;margin:1px 0;'>{r['title']}</div>",
                        unsafe_allow_html=True
                    )

                # Leave records (by person)
                day_leaves = [l for l in leaves if l["date"] == d.isoformat()]
                for l in day_leaves[:2]:
                    st.markdown(
                        f"<div style='background:#8b5cf6;color:white;font-size:0.68rem;"
                        f"padding:1px 4px;border-radius:4px;margin:1px 0;'>🏖 {l['person']}</div>",
                        unsafe_allow_html=True
                    )

                total_extra = len(day_records) + len(day_leaves) - 4
                if total_extra > 0:
                    st.caption(f"+{total_extra} more")

def render_week_view(records: list, leaves: list, current: date):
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

            day_leaves = [l for l in leaves if l["date"] == d.isoformat()]
            for l in day_leaves:
                st.markdown(
                    f"<div style='background:#8b5cf6;color:white;font-size:0.75rem;"
                    f"padding:3px 6px;border-radius:4px;margin:3px 0;'>🏖 {l['person']}</div>",
                    unsafe_allow_html=True
                )

def render_year_view(records: list, leaves: list, current: date):
    year = current.year
    st.subheader(str(year))

    # Year selector
    years = list(range(date.today().year - 5, date.today().year + 6))
    selected_year = st.selectbox("Select Year", years, index=years.index(year), key="year_view_select")
    if selected_year != year:
        st.session_state.current_date = date(selected_year, 1, 1)
        st.rerun()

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

                mini_lines = []
                for week in weeks:
                    line_parts = []
                    for d in week:
                        if d.month != m_date.month:
                            line_parts.append("·")
                        else:
                            day_recs = [r for r in records if r["date"] == d.isoformat()]
                            day_leaves = [l for l in leaves if l["date"] == d.isoformat()]
                            if d.weekday() == 6:
                                line_parts.append(f"[{d.day}]")
                            elif day_leaves:
                                line_parts.append(f"#{d.day}")
                            elif any(r["type"] == "holiday" for r in day_recs):
                                line_parts.append(f"**{d.day}**")
                            elif day_recs:
                                line_parts.append(f"*{d.day}*")
                            else:
                                line_parts.append(str(d.day))
                    mini_lines.append(" ".join(line_parts))
                st.code("\n".join(mini_lines), language=None)

# ======================
# MAIN APP
# ======================
def main_app():
    email = st.session_state.email
    data = load_data(email)
    records = data["records"]
    leaves = data["leaves"]

    # ---------- Sidebar ----------
    with st.sidebar:
        st.write(f"👤 **{email}**")
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.email = None
            st.rerun()

        st.markdown("---")

        # 1. Support the writer
        st.markdown("### ☕ Support the Writer")
        st.link_button(
            "Buy me a coffee",
            "https://buymeacoffee.com/itmasterngw",
            use_container_width=True
        )
        st.caption("Thank you for your support!")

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
                    data["records"] = records
                    save_data(email, data)
                    st.success("Record saved!")
                    st.rerun()

        st.markdown("---")
        # 2. Import Annual Leave
        st.subheader("🏖 Import Annual Leave")
        st.caption("Upload CSV or Excel with columns: **Person**, **Date** (YYYY-MM-DD)")

        uploaded = st.file_uploader("Choose file", type=["csv", "xlsx", "xls"])

        if uploaded:
            try:
                if uploaded.name.endswith(".csv"):
                    df = pd.read_csv(uploaded)
                else:
                    df = pd.read_excel(uploaded)

                # Normalize column names
                df.columns = [c.strip().lower() for c in df.columns]
                
                if "person" not in df.columns or "date" not in df.columns:
                    st.error("File must contain columns named **Person** and **Date**")
                else:
                    st.write("Preview:")
                    st.dataframe(df.head())

                    if st.button("Import Leave Data", type="primary"):
                        new_leaves = []
                        for _, row in df.iterrows():
                            try:
                                p = str(row["person"]).strip()
                                d = pd.to_datetime(row["date"]).date().isoformat()
                                new_leaves.append({
                                    "id": uid(),
                                    "person": p,
                                    "date": d
                                })
                            except Exception:
                                continue

                        # Merge (avoid exact duplicates)
                        existing = {(l["person"], l["date"]) for l in leaves}
                        added = 0
                        for nl in new_leaves:
                            key = (nl["person"], nl["date"])
                            if key not in existing:
                                leaves.append(nl)
                                existing.add(key)
                                added += 1

                        data["leaves"] = leaves
                        save_data(email, data)
                        st.success(f"Imported {added} leave record(s)!")
                        st.rerun()
            except Exception as e:
                st.error(f"Error reading file: {e}")

        # Show current leave summary
        if leaves:
            st.markdown("**Current Leave Records**")
            leave_df = pd.DataFrame(leaves)
            st.dataframe(leave_df[["person", "date"]].sort_values("date"), use_container_width=True)
            
            if st.button("Clear All Leave Data", type="secondary"):
                data["leaves"] = []
                save_data(email, data)
                st.rerun()

    # ---------- Main Area ----------
    st.title("📅 My Calendar")

    if view == "Month":
        render_month_view(records, leaves, st.session_state.current_date)
    elif view == "Week":
        render_week_view(records, leaves, st.session_state.current_date)
    else:
        render_year_view(records, leaves, st.session_state.current_date)

    # ---------- Records List ----------
    st.markdown("---")
    st.subheader("📋 All Records (Personal & Holidays)")

    filter_type = st.selectbox("Filter", ["All", "Personal", "Holidays"], key="filter")
    filtered = records
    if filter_type == "Personal":
        filtered = [r for r in records if r["type"] == "personal"]
    elif filter_type == "Holidays":
        filtered = [r for r in records if r["type"] == "holiday"]

    filtered = sorted(filtered, key=lambda x: x["date"])

    if not filtered:
        st.info("No personal/holiday records yet.")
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
                    data["records"] = records
                    save_data(email, data)
                    st.rerun()

            if st.session_state.get("editing") == r["id"]:
                with st.form(f"edit_form_{r['id']}"):
                    new_title = st.text_input("Title", value=r["title"])
                    new_type = st.selectbox(
                        "Type", ["personal", "holiday"],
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
                            data["records"] = records
                            save_data(email, data)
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
