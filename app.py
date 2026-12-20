import streamlit as st
import pandas as pd
import plotly.express as px

# ---------- Page setup ----------
st.set_page_config(page_title="Analysing the Drivers of Airline Passenger Satisfaction: Service Quality, Passenger Segments and Flight Delays", page_icon="✈️", layout="wide")

CLASS_ORDER = ["Eco", "Eco Plus", "Business"]
DELAY_ORDER = ["On time", "Short (1-30)", "Medium (31-120)", "Long (120+)"]
RATING_COLS = ["Inflight wifi service", "Departure/Arrival time convenient", "Ease of Online booking",
               "Gate location", "Food and drink", "Online boarding", "Seat comfort",
               "Inflight entertainment", "On-board service", "Leg room service",
               "Checkin service", "Inflight service", "Cleanliness"]


@st.cache_data
def load_data():
    return pd.read_csv("data/airline_clean.csv")


df = load_data()

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")
classes = st.sidebar.multiselect("Class", CLASS_ORDER, default=CLASS_ORDER)
travel_options = sorted(df["Type of Travel"].unique())
travel = st.sidebar.multiselect("Type of Travel", travel_options, default=travel_options)
customer_options = sorted(df["Customer Type"].unique())
customer = st.sidebar.multiselect("Customer Type", customer_options, default=customer_options)
age_min, age_max = int(df["Age"].min()), int(df["Age"].max())
age_range = st.sidebar.slider("Age range", age_min, age_max, (age_min, age_max))

filtered = df[
    df["Class"].isin(classes)
    & df["Type of Travel"].isin(travel)
    & df["Customer Type"].isin(customer)
    & df["Age"].between(age_range[0], age_range[1])
]

# ---------- Title and KPI cards ----------
st.title("✈️ Airline Passenger Satisfaction Dashboard")
st.caption("Which services and passenger groups drive satisfaction, and how much do delays hurt it? "
           "Use the filters on the left to explore.")

if filtered.empty:
    st.warning("No passengers match the selected filters. Please widen your selection.")
    st.stop()

overall_rate = df["Satisfied Flag"].mean() * 100
rate = filtered["Satisfied Flag"].mean() * 100

k1, k2, k3, k4 = st.columns(4)
k1.metric("Passengers", f"{len(filtered):,}")
k2.metric("Satisfaction rate", f"{rate:.1f}%", delta=f"{rate - overall_rate:+.1f} pts vs all passengers")
k3.metric("Avg departure delay", f"{filtered['Departure Delay in Minutes'].mean():.1f} min")
k4.metric("Avg flight distance", f"{filtered['Flight Distance'].mean():,.0f}")

# ---------- Tabs (navigation) ----------
tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Service drivers", "Passenger profile", "Delays"])

# ----- Tab 1: Overview -----
with tab1:
    col_a, col_b = st.columns([3, 2])
    with col_a:
        g = (filtered.groupby(["Class", "Type of Travel"])["Satisfied Flag"].mean().mul(100).round(1).reset_index())
        fig1 = px.bar(g, x="Class", y="Satisfied Flag", color="Type of Travel", barmode="group",
                      text="Satisfied Flag", category_orders={"Class": CLASS_ORDER},
                      title="Satisfaction rate by class and type of travel",
                      labels={"Satisfied Flag": "Satisfied passengers (%)"})
        st.plotly_chart(fig1)
    with col_b:
        fig7 = px.pie(filtered, names="Class", hole=0.5, category_orders={"Class": CLASS_ORDER},
                      title="Share of passengers by class")
        st.plotly_chart(fig7)

# ----- Tab 2: Service drivers -----
with tab2:
    corr = filtered[RATING_COLS].corrwith(filtered["Satisfied Flag"]).dropna()
    ip = pd.DataFrame({"Service": corr.index,
                       "Mean rating": filtered[RATING_COLS].mean()[corr.index].values,
                       "Correlation": corr.values})
    col_a, col_b = st.columns(2)
    with col_a:
        c = ip.sort_values("Correlation")
        fig2 = px.bar(c, x="Correlation", y="Service", orientation="h",
                      title="Correlation of each service rating with satisfaction")
        st.plotly_chart(fig2)
    with col_b:
        fig6 = px.scatter(ip, x="Mean rating", y="Correlation", hover_name="Service",
                          title="Service performance vs importance")
        fig6.add_vline(x=ip["Mean rating"].mean(), line_dash="dash")
        fig6.add_hline(y=ip["Correlation"].mean(), line_dash="dash")
        st.plotly_chart(fig6)
    st.caption("Hover over a dot to see the service. Low rating plus high correlation = priority to improve. "
               "Correlation does not prove causation.")

# ----- Tab 3: Passenger profile -----
with tab3:
    a = filtered.groupby("Age")["Satisfied Flag"].agg(["mean", "size"]).reset_index()
    a = a[a["size"] >= 30]
    a["Satisfied Flag"] = a["mean"] * 100
    fig3 = px.line(a, x="Age", y="Satisfied Flag", markers=True,
                   title="Satisfaction rate by passenger age",
                   labels={"Satisfied Flag": "Satisfied passengers (%)"})
    st.plotly_chart(fig3)
    col_a, col_b = st.columns(2)
    with col_a:
        fig4 = px.histogram(filtered, x="Flight Distance", color="satisfaction", nbins=40,
                            barmode="overlay", opacity=0.6,
                            title="Flight distance distribution by satisfaction")
        st.plotly_chart(fig4)
    with col_b:
        fig5 = px.box(filtered, x="Class", y="Flight Distance", color="satisfaction",
                      category_orders={"Class": CLASS_ORDER},
                      title="Flight distance by class and satisfaction")
        st.plotly_chart(fig5)

# ----- Tab 4: Delays -----
with tab4:
    d = (filtered.groupby("Delay Category")["Satisfied Flag"].mean().mul(100).round(1).reset_index())
    fig8 = px.bar(d, x="Delay Category", y="Satisfied Flag", text="Satisfied Flag",
                  category_orders={"Delay Category": DELAY_ORDER},
                  title="Satisfaction rate by departure delay",
                  labels={"Satisfied Flag": "Satisfied passengers (%)"})
    st.plotly_chart(fig8)
    sample = filtered.sample(min(5000, len(filtered)), random_state=42)
    fig9 = px.scatter(sample, x="Departure Delay in Minutes", y="Arrival Delay in Minutes",
                      color="satisfaction", opacity=0.5,
                      title="Departure vs arrival delay (random sample of 5,000)")
    st.plotly_chart(fig9)
    st.caption("Most flights depart on time, and arrival delay follows departure delay very closely.")

# ---------- Data table ----------
with st.expander("View filtered data"):
    st.dataframe(filtered.head(200))
    st.download_button("Download filtered data as CSV", filtered.to_csv(index=False), "filtered_data.csv", "text/csv")