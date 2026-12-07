# Filter data for the selected date
    df = df_raw[df_raw['Arrival_Date'] == selected_date].copy()
    df['TAT_Scan_to_Result'] = (df['ResultDateTime'] - df['FirstScanDateTime']).dt.total_seconds() / 60
    df['TAT_Reg_to_Result'] = (df['ResultDateTime'] - df['RegistrationDateTime']).dt.total_seconds() / 60

    # =========================================================
    # NEW: SPECIFIC TEST FILTER & TIMING ANALYSIS
    # =========================================================
    st.markdown("---")
    st.subheader("🔍 Specific Test Timing & Performance Explorer")

    available_tests = sorted(df[COL_TEST_NAME].dropna().unique().tolist())
    
    col_test_sel, col_test_info = st.columns([1.5, 2.5])
    with col_test_sel:
        selected_test = st.selectbox(
            "🧪 Select a Specific Test to Inspect:",
            options=["-- Select a Test --"] + available_tests,
            index=0,
            help="Choose a test from the selected date to inspect its exact execution times, hourly volume, and TAT."
        )

    if selected_test != "-- Select a Test --":
        df_test = df[df[COL_TEST_NAME] == selected_test].copy()
        df_test['Arrival_Hour'] = df_test['FirstScanDateTime'].dt.hour

        # Test-specific summary metrics
        t_count = len(df_test)
        t_avg_tat = df_test['TAT_Scan_to_Result'].mean()
        t_med_tat = df_test['TAT_Scan_to_Result'].median()
        t_p90_tat = df_test['TAT_Scan_to_Result'].quantile(0.90)
        t_category = df_test['Assay_Category'].iloc[0] if not df_test.empty else "N/A"

        with col_test_info:
            st.info(
                f"**Selected Test:** `{selected_test}` ({t_category})  |  "
                f"**Count:** `{t_count:,}`  |  "
                f"**Avg TAT:** `{t_avg_tat:.1f} min`  |  "
                f"**Median TAT:** `{t_med_tat:.1f} min`  |  "
                f"**90th %ile TAT:** `{t_p90_tat:.1f} min`"
            )

        # Hourly Breakdown for the Selected Test (Count + Avg TAT)
        hourly_test_stats = df_test.groupby('Arrival_Hour').agg(
            Test_Count=(COL_TEST_NAME, 'count'),
            Avg_TAT=('TAT_Scan_to_Result', 'mean')
        ).reindex(range(24)).fillna({'Test_Count': 0})

        hours_labels = [f"{h:02d}:00" for h in range(24)]

        fig_test_time = make_subplots(specs=[[{"secondary_y": True}]])
        fig_test_time.add_trace(
            go.Bar(
                x=hours_labels,
                y=hourly_test_stats['Test_Count'],
                name="Test Volume",
                marker_color='#1f77b4',
                opacity=0.75
            ),
            secondary_y=False
        )
        fig_test_time.add_trace(
            go.Scatter(
                x=hours_labels,
                y=hourly_test_stats['Avg_TAT'].round(1),
                name="Avg TAT (Min)",
                mode='lines+markers',
                line=dict(color='#d62728', width=3),
                marker=dict(size=8)
            ),
            secondary_y=True
        )
        fig_test_time.update_layout(
            title=f"Hourly Volume & Turnaround Time for '{selected_test}' on {selected_date}",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=10, r=10, t=50, b=10),
            height=350
        )
        fig_test_time.update_xaxes(title_text="Hour of First Scan")
        fig_test_time.update_yaxes(title_text="Number of Tests", secondary_y=False)
        fig_test_time.update_yaxes(title_text="Avg TAT (Minutes)", secondary_y=True)

        st.plotly_chart(fig_test_time, use_container_width=True)

        # Detailed timestamp log for every execution of this test on that date
        with st.expander(f"📋 View Individual Sample Timestamps for '{selected_test}' ({t_count:,} records)"):
            log_cols = [
                COL_SAMPLE_ID, COL_INSTRUMENT, COL_MATERIAL,
                'RegistrationDateTime', 'FirstScanDateTime', 'ResultDateTime', 'ValidationDateTime',
                'TAT_Scan_to_Result'
            ]
            # Keep only columns that exist in df_test
            existing_log_cols = [c for c in log_cols if c in df_test.columns]
            test_log_df = df_test[existing_log_cols].sort_values('FirstScanDateTime').copy()
            test_log_df['TAT_Scan_to_Result'] = test_log_df['TAT_Scan_to_Result'].round(2)
            test_log_df.rename(columns={'TAT_Scan_to_Result': 'Scan-to-Result TAT (Min)'}, inplace=True)
            st.dataframe(test_log_df, use_container_width=True, hide_index=True)
