import sys
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit import runtime
from streamlit.web import cli as stcli

# ==========================================
# 1. MAIN DASHBOARD FUNCTION
# ==========================================
def main():
    # Website Configuration
    st.set_page_config(page_title="Executive Sales Dashboard", layout="wide", page_icon="📈")
    st.title("📈 Executive Sales & Insights Dashboard")
    st.markdown(
        "Explore your product performance, daily trends, and use the "
        "AI-style prompt at the bottom to ask your data questions!"
    )
    st.divider()

    # Data Loading
    @st.cache_data
    def load_data():
        """Loads and cleans the online sales data from the CSV file."""
        try:
            df_data = pd.read_csv('Online sales1.csv')
        except FileNotFoundError:
            st.error("⚠️ 'Online sales1.csv' not found. Ensure it is in the same folder.")
            return pd.DataFrame(), []

        columns = [
            'Lotto', 'Bingo', 'Crossword', 'Terdrup', 'Crossword Paradise',
            'Spin the Wheel', 'Race 6', 'Pick 3', 'Pick 4', 'Spin Roulette'
        ]

        for col_name in columns:
            if col_name in df_data.columns:
                df_data[col_name] = pd.to_numeric(
                    df_data[col_name].astype(str).str.replace(',', '').str.replace('"', ''),
                    errors='coerce'
                )

        df_data['Date'] = pd.to_datetime(
            df_data['Date'].astype(str).str.strip(), errors='coerce', dayfirst=True
        )
        df_data = df_data.dropna(subset=['Date'])
        df_data['Day of Week'] = df_data['Date'].dt.day_name()
        df_data['Month'] = df_data['Date'].dt.month_name()
        df_data['Total Sales'] = df_data[columns].sum(axis=1)

        return df_data, columns

    df, product_cols = load_data()

    if not df.empty:
        # --- Pre-calculations for Insights ---
        total_revenue = df['Total Sales'].sum()
        avg_daily = df['Total Sales'].mean()
        
        product_totals = df[product_cols].sum().sort_values(ascending=False)
        best_product = product_totals.index[0]
        best_product_sales = product_totals.iloc[0]

        days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_totals = df.groupby('Day of Week')['Total Sales'].sum().reindex(days_order)
        
        best_day = day_totals.idxmax()
        best_day_sales = day_totals.max()

        # KPI Metrics Row
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Revenue", f"${total_revenue:,.0f}")
        col2.metric("Avg Daily Sales", f"${avg_daily:,.0f}")
        col3.metric("Top Product", best_product, f"${best_product_sales:,.0f}")
        col4.metric("Best Day", best_day, f"${best_day_sales:,.0f}")

        # Visuals
        custom_colors = px.colors.qualitative.Prism
        tab1, tab2, tab3 = st.tabs(["📊 Main Charts", "📈 Timeline Trend", "🗄️ Raw Data Table"])

        with tab1:
            row1_col1, row1_col2 = st.columns(2)
            with row1_col1:
                fig_donut = px.pie(names=product_totals.index, values=product_totals.values, hole=0.4,
                                 title='Total Revenue Share by Product', color_discrete_sequence=custom_colors)
                st.plotly_chart(fig_donut, use_container_width=True)
            with row1_col2:
                df_long = df.melt(id_vars=['Date', 'Day of Week'], value_vars=product_cols, var_name='Product', value_name='Sales')
                day_prod = df_long.groupby(['Day of Week', 'Product'])['Sales'].sum().reset_index()
                day_prod['Day of Week'] = pd.Categorical(day_prod['Day of Week'], categories=days_order, ordered=True)
                fig_bar = px.bar(day_prod.sort_values('Day of Week'), x='Day of Week', y='Sales', color='Product',
                                title='Weekly Sales Breakdown', barmode='group', color_discrete_sequence=custom_colors)
                st.plotly_chart(fig_bar, use_container_width=True)

        with tab2:
            fig_area = px.area(df_long.sort_values('Date'), x='Date', y='Sales', color='Product',
                             title='Daily Sales Timeline', color_discrete_sequence=custom_colors)
            st.plotly_chart(fig_area, use_container_width=True)

        with tab3:
            pivot = df.groupby('Day of Week')[product_cols].sum().reindex(days_order).reset_index()
            st.dataframe(pivot.style.format(subset=product_cols, formatter="${:,.0f}"), use_container_width=True)

        st.divider()

        # ==========================================
        # 2. THE ULTIMATE SMART INSIGHTS ENGINE
        # ==========================================
        st.subheader("🤖 Ask Your Data a Question")
        st.markdown(
            "Try: **'risk report'**, **'is the business consistent?'**, "
            "**'best month'**, **'compare Lotto vs Bingo'**, or **'milestone check'**"
        )

        user_query = st.text_input("Search Insights:", placeholder="Type here...")

        if user_query:
            q = user_query.lower()

            # 1. RISK & STABILITY (Entropy/Variation)
            if "risk" in q or "unstable" in q or "struggling" in q:
                low_performers = product_totals.tail(3)
                st.warning(f"⚠️ **Risk Analysis:** Your 3 lowest products contribute only "
                           f"**${low_performers.sum():,.0f}** combined. "
                           f"Struggling: {', '.join(low_performers.index)}.")
                
            # 2. CONSISTENCY (Volatility Check)
            elif "consistent" in q or "steady" in q:
                std_dev = df['Total Sales'].std()
                if std_dev < (avg_daily * 0.2):
                    st.success(f"✅ **Stability Report:** Business is highly consistent. Daily fluctuations are minimal.")
                else:
                    st.info(f"📊 **Stability Report:** Sales are volatile. Standard deviation is **${std_dev:,.0f}** relative to a **${avg_daily:,.0f}** average.")

            # 3. SEASONALITY (Month-over-Month)
            elif "month" in q or "seasonal" in q:
                month_data = df.groupby('Month')['Total Sales'].sum().sort_values(ascending=False)
                st.info(f"📅 **Seasonality:** Your best month is **{month_data.index[0]}** (${month_data.iloc[0]:,.0f}).")

            # 4. PREDICTIVE MILESTONE (Milestone Tracker)
            elif "milestone" in q or "target" in q or "goal" in q:
                target = 1000000 
                remaining = target - total_revenue
                days_needed = remaining / avg_daily if avg_daily > 0 else 0
                if remaining > 0:
                    st.info(f"🎯 **Goal Tracker:** You are **${remaining:,.0f}** away from $1M. At your current pace, you'll hit this in approximately **{int(days_needed)} days**.")
                else:
                    st.success(f"🎊 **Goal Tracker:** You've smashed the $1M goal!")

            # 5. PRODUCT BATTLE (Comparison)
            elif "compare" in q and "vs" in q:
                parts = q.replace("compare", "").split("vs")
                p1, p2 = parts[0].strip().title(), parts[1].strip().title()
                if p1 in product_cols and p2 in product_cols:
                    diff = product_totals[p1] - product_totals[p2]
                    winner = p1 if diff > 0 else p2
                    st.info(f"⚖️ **Battle:** {p1} vs {p2}. **{winner}** is leading by **${abs(diff):,.0f}**.")
                else:
                    st.error("Make sure you type product names correctly (e.g., Lotto, Bingo, Race 6).")

            # 6. WEEKEND VS WEEKDAY
            elif "weekend" in q:
                wknd = day_totals[['Saturday', 'Sunday']].sum()
                wkdy = total_revenue - wknd
                st.write(f"🏢 **Work Week:** ${wkdy:,.0f} | 🍹 **Weekend:** ${wknd:,.0f}")

            # 7. BASIC STATS
            elif "top" in q or "best" in q:
                st.success(f"🏆 **{best_product}** is the leader (${best_product_sales:,.0f}).")
            elif "average" in q:
                st.info(f"📈 Daily Average: **${avg_daily:,.0f}**")
            else:
                st.write("🔍 *I'm not sure about that. Try asking about 'risk', 'milestones', or 'comparisons'.*")

# ==========================================
# 3. EXECUTION HANDLER
# ==========================================
if __name__ == '__main__':
    if runtime.exists():
        main()
    else:
        sys.argv = ["streamlit", "run", sys.argv[0]]
        sys.exit(stcli.main())
        