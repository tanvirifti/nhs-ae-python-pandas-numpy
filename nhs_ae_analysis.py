import pandas as pd
import numpy as np
import os

XLS_PATH = "data/Monthly-AE-Time-Series-August2010-to-April2026.xls"

# ── LOAD ──────────────────────────────────────────────────────────────────────

df_act_raw  = pd.read_excel(XLS_PATH, sheet_name="Activity",    engine="xlrd", header=13)
df_perf_raw = pd.read_excel(XLS_PATH, sheet_name="Performance", engine="xlrd", header=13)

print(f"Activity sheet   : {df_act_raw.shape[0]} rows, {df_act_raw.shape[1]} columns")
print(f"Performance sheet: {df_perf_raw.shape[0]} rows, {df_perf_raw.shape[1]} columns")
print(f"\nActivity columns:\n  {list(df_act_raw.columns)}")
print(f"\nPerformance columns:\n  {list(df_perf_raw.columns)}")
print(f"\nActivity — first 3 rows:\n{df_act_raw.head(3).to_string()}")
print(f"\nActivity — last 3 rows:\n{df_act_raw.tail(3).to_string()}")
print(f"\nActivity — basic stats:\n{df_act_raw.describe().round(1).to_string()}")

# ── SELECT & RENAME COLUMNS ───────────────────────────────────────────────────

df_act = df_act_raw[[
    "Period",
    "Type 1 Departments - Major A&E",
    "Type 2 Departments - Single Specialty",
    "Type 3 Departments - Other A&E/Minor Injury Unit",
    "Total Attendances",
    "Emergency Admissions via Type 1 A&E",
    "Total Emergency Admissions via A&E",
    "Total Emergency Admissions",
    "Number of patients spending >4 hours from decision to admit to admission",
    "Number of patients spending >12 hours from decision to admit to admission"
]].copy()

df_act = df_act.rename(columns={
    "Period"                                                                    : "Period",
    "Type 1 Departments - Major A&E"                                            : "T1_Attendances",
    "Type 2 Departments - Single Specialty"                                     : "T2_Attendances",
    "Type 3 Departments - Other A&E/Minor Injury Unit"                          : "T3_Attendances",
    "Total Attendances"                                                         : "Total_Attendances",
    "Emergency Admissions via Type 1 A&E"                                       : "Emergency_Admissions_T1",
    "Total Emergency Admissions via A&E"                                        : "Emergency_Admissions_AE",
    "Total Emergency Admissions"                                                : "Total_Emergency_Admissions",
    "Number of patients spending >4 hours from decision to admit to admission"  : "Over4h_Admit",
    "Number of patients spending >12 hours from decision to admit to admission" : "Over12h_Admit"
})

df_perf = df_perf_raw[[
    "Period",
    "Total Attendances < 4 hours",
    "Total Attendances > 4 hours",
    "Percentage in 4 hours or less (all)",
    "Percentage in 4 hours or less (type 1)"
]].copy()

df_perf = df_perf.rename(columns={
    "Period"                                 : "Period",
    "Total Attendances < 4 hours"            : "Within4h",
    "Total Attendances > 4 hours"            : "Over4h",
    "Percentage in 4 hours or less (all)"    : "Pct_Within4h_All",
    "Percentage in 4 hours or less (type 1)" : "Pct_Within4h_T1"
})

# Downcast numeric columns to reduce memory usage
df_act["T1_Attendances"]    = df_act["T1_Attendances"].astype(np.float64)
df_act["Total_Attendances"] = df_act["Total_Attendances"].astype(np.float64)

print(f"\nAfter rename — Activity columns  : {list(df_act.columns)}")
print(f"After rename — Performance columns: {list(df_perf.columns)}")
print(f"Memory usage after cast: {df_act.memory_usage(deep=True).sum() / 1024:.1f} KB")

# ── MISSING VALUES & DUPLICATES ───────────────────────────────────────────────

print(f"\nMissing values — Activity:\n{df_act.isnull().sum().to_string()}")
print(f"\nMissing % — Activity:\n{(df_act.isnull().mean() * 100).round(2).to_string()}")

# Drop rows where Period is missing — metadata bleed from XLS header/footer
print(f"\nRows before dropna: {len(df_act)}")
df_act  = df_act.dropna(subset=["Period"])
df_perf = df_perf.dropna(subset=["Period"])
print(f"Rows after dropna : {len(df_act)}")

# Early years did not mandate 12hr breach recording — fill with 0
df_act["Over12h_Admit"] = df_act["Over12h_Admit"].fillna(0)

# Keep a safe copy before further transformations
df_act_backup = df_act.copy()

print(f"\nDuplicate Period rows — Activity   : {df_act.duplicated(subset='Period').sum()}")
print(f"Duplicate Period rows — Performance: {df_perf.duplicated(subset='Period').sum()}")

if df_act.duplicated(subset="Period").sum() > 0:
    df_act = df_act.drop_duplicates(subset="Period")

# ── DATE PARSING & FEATURE ENGINEERING ───────────────────────────────────────

df_act["Period"]  = pd.to_datetime(df_act["Period"])
df_perf["Period"] = pd.to_datetime(df_perf["Period"])

# Filter from Aug 2010 — start of NHS monthly collection
# Note: pre-June 2015 figures are estimates apportioned from weekly data (NHS caveat)
df_act  = df_act[df_act["Period"] >= "2010-08-01"].reset_index(drop=True)
df_perf = df_perf[df_perf["Period"] >= "2010-08-01"].reset_index(drop=True)

print(f"\nDate range: {df_act['Period'].min().strftime('%b %Y')} → {df_act['Period'].max().strftime('%b %Y')}")

df_act["Year"]         = df_act["Period"].dt.year
df_act["Month"]        = df_act["Period"].dt.month
df_act["Month_Name"]   = df_act["Period"].dt.strftime("%b")
df_act["Quarter"]      = df_act["Period"].dt.quarter
df_act["Day_of_Year"]  = df_act["Period"].dt.day_of_year
df_act["Financial_Year"] = df_act["Period"].apply(
    lambda x: f"{x.year}/{str(x.year+1)[2:]}" if x.month >= 4
    else f"{x.year-1}/{str(x.year)[2:]}"
)

print(f"Financial years  : {sorted(df_act['Financial_Year'].unique())}")
print(f"\nSample with date features:\n{df_act[['Period','Year','Month','Quarter','Financial_Year']].head(4).to_string()}")

# ── MERGE SHEETS ──────────────────────────────────────────────────────────────

df = df_act.merge(df_perf, on="Period", how="inner")
print(f"\nMerged shape: {df.shape}")
print(f"Unmatched rows: {len(df_act) - len(df)}")

# Structural overview of merged dataset
print("\nDataset info:")
df.info()

# ── KPI CALCULATIONS ──────────────────────────────────────────────────────────

# Convert 0-1 proportion to percentage
df["4hr_Performance_%"]    = np.round(df["Pct_Within4h_All"] * 100, 2)
df["4hr_Performance_T1_%"] = np.round(df["Pct_Within4h_T1"] * 100, 2)

df["T1_Share_%"] = np.round(df["T1_Attendances"] / df["Total_Attendances"] * 100, 2)

df["Emergency_Admission_Rate_%"] = np.round(
    df["Emergency_Admissions_T1"] / df["T1_Attendances"] * 100, 2
)

df["Over12h_per_1000_T1"] = np.round(
    df["Over12h_Admit"] / df["T1_Attendances"] * 1000, 3
)

df["Not_Within4h"] = (df["Total_Attendances"] - df["Within4h"]).round(0)

# ── NUMPY STATISTICS ──────────────────────────────────────────────────────────

perf = df["4hr_Performance_%"].values

print(f"\n4hr Performance — England (2015-2026)")
print(f"  Mean            : {np.mean(perf):.2f}%")
print(f"  Median          : {np.median(perf):.2f}%")
print(f"  Std deviation   : {np.std(perf):.2f}%")
print(f"  Variance        : {np.var(perf):.4f}")
print(f"  Min             : {np.min(perf):.2f}%  ({df.loc[np.argmin(perf),'Period'].strftime('%b %Y')})")
print(f"  Max             : {np.max(perf):.2f}%  ({df.loc[np.argmax(perf),'Period'].strftime('%b %Y')})")
print(f"  Worst month idx : {np.argmin(perf)}")
print(f"  Best month idx  : {np.argmax(perf)}")

for p in [10, 25, 50, 75, 90, 95]:
    print(f"  {p}th percentile : {np.percentile(perf, p):.2f}%")

print(f"  Months at 95%+  : {(perf >= 95).sum()} of {len(perf)}")

# ── NUMPY ARRAY OPERATIONS ────────────────────────────────────────────────────

total_arr = df["Total_Attendances"].values
print(f"\nnumpy array — shape: {total_arr.shape}, dtype: {total_arr.dtype}")

month_idx   = np.arange(1, len(df) + 1)
target_line = np.linspace(95.0, 95.0, len(df))

# Reshape to 12-month blocks to compare year-by-year
perf_60     = perf[:60].reshape(12, 5)
transposed  = perf_60.T
print(f"\nReshaped perf array (12 x 5): {perf_60.shape}")
print(f"Transposed (5 x 12)         : {transposed.shape}")
print(f"Row means (monthly avg over 5 yrs): {np.round(perf_60.mean(axis=1), 2)}")

# Broadcasting — gap to NHS target across all months
gap_to_target = target_line - perf
print(f"\nBroadcasting — gap to 95% target:")
print(f"  Mean gap    : {np.mean(gap_to_target):.2f} pp")
print(f"  Months above: {(gap_to_target <= 0).sum()}")

# Safe stats ignoring NaN
perf_with_nan = perf.copy().astype(float)
perf_with_nan[[3, 15, 40]] = np.nan
print(f"\nNaN handling:")
print(f"  np.isnan count : {np.isnan(perf_with_nan).sum()}")
print(f"  np.nanmean     : {np.nanmean(perf_with_nan):.2f}%")
print(f"  np.nanmedian   : {np.nanmedian(perf_with_nan):.2f}%")
print(f"  np.nanstd      : {np.nanstd(perf_with_nan):.2f}%")

unique_years = np.unique(df["Year"].values)
year_counts  = np.bincount(df["Year"].values - df["Year"].values.min())
print(f"\nnp.unique() years     : {unique_years}")
print(f"np.bincount() months  : {dict(zip(unique_years, year_counts[year_counts > 0]))}")

# Vectorised grading function applied across the full array
def performance_grade(p):
    if p >= 95:   return "On Target"
    elif p >= 90: return "Near Target"
    elif p >= 85: return "Below Target"
    else:         return "Poor"

grade_fn = np.vectorize(performance_grade)
df["Performance_Grade"] = grade_fn(perf)

df["Winter_Flag"] = np.where(df["Month"].isin([11, 12, 1, 2, 3]), "Winter", "Non-Winter")
df["Target_Met"]  = np.where(df["4hr_Performance_%"] >= 95, True, False)

print(f"\nPerformance Grade distribution:\n{df['Performance_Grade'].value_counts().to_string()}")

# ── SELECTION & FILTERING ─────────────────────────────────────────────────────

# loc — label-based
print(f"\nloc — first row key fields:")
print(df.loc[0, ["Period","Total_Attendances","4hr_Performance_%"]])

print(f"\nloc — Jan 2020 onwards:")
print(df.loc[df["Period"] >= "2020-01-01", ["Period","Total_Attendances","4hr_Performance_%"]].head(4).to_string())

# iloc — position-based
print(f"\niloc — last 3 rows, first 4 columns:")
print(df.iloc[-3:, :4].to_string())

print(f"\niloc — every 12th row (annual sample):")
print(df.iloc[::12][["Period","4hr_Performance_%"]].to_string())

print(f"\niloc — rows 10 to 15, columns 2 to 5:")
print(df.iloc[10:15, 2:5].to_string())

# Boolean indexing
worst_months = df[df["4hr_Performance_%"] < 80]
print(f"\nMonths below 80% performance: {len(worst_months)}")
if len(worst_months) > 0:
    print(worst_months[["Period","4hr_Performance_%"]].to_string())

# isin
recent = df[df["Year"].isin([2023, 2024, 2025])]
print(f"\nRecords from 2023-2025: {len(recent)}")

# query — boolean filter using column expression
high_pressure = df[df["Emergency_Admission_Rate_%"] > 30]
print(f"\nMonths with emergency admission rate > 30%: {len(high_pressure)}")

below_target = df.query("`4hr_Performance_%` < 90 and Year >= 2022")
print(f"Post-2022 months below 90%: {len(below_target)}")

# ── STRING OPERATIONS ─────────────────────────────────────────────────────────

df["FY_Label_Upper"]  = df["Financial_Year"].str.upper()
df["FY_Label_Lower"]  = df["Financial_Year"].str.lower()
df["FY_Start_Year"]   = df["Financial_Year"].str[:4]
df["FY_End_Short"]    = df["Financial_Year"].str[-2:]
df["Has_2020"]        = df["Financial_Year"].str.contains("2020")
df["FY_Clean"]        = df["Financial_Year"].str.replace("/", "-")
df["FY_Label_Length"] = df["Financial_Year"].str.len()
df["Starts_With_20"]  = df["Financial_Year"].str.startswith("20")
df["Ends_With_26"]    = df["Financial_Year"].str.endswith("26")
df["FY_Year_Extract"] = df["Financial_Year"].str.extract(r"(\d{4})")
df["Month_Upper"]     = df["Month_Name"].str.upper()

print(f"\nString operations sample:")
print(df[["Financial_Year","FY_Label_Upper","FY_Start_Year","FY_Clean","FY_Label_Length","FY_Year_Extract"]].head(3).to_string())
print(f"str.contains('2020') count : {df['Has_2020'].sum()}")
print(f"str.startswith('20') count : {df['Starts_With_20'].sum()}")
print(f"str.len() unique values    : {df['FY_Label_Length'].unique()}")

df.drop(columns=["FY_Label_Upper","FY_Label_Lower","FY_Start_Year","FY_End_Short",
                  "Has_2020","FY_Clean","FY_Label_Length","Starts_With_20",
                  "Ends_With_26","FY_Year_Extract","Month_Upper"], inplace=True)

# ── BINNING ───────────────────────────────────────────────────────────────────

df["Performance_Band"] = pd.cut(
    df["4hr_Performance_%"],
    bins=[0, 80, 85, 90, 95, 100],
    labels=["Poor (<80%)", "Low (80-85%)", "Below Target (85-90%)",
            "Near Target (90-95%)", "On Target (95%+)"],
    right=True
)

df["Attendance_Quartile"] = pd.qcut(
    df["Total_Attendances"],
    q=4,
    labels=["Q1 Lowest", "Q2 Low", "Q3 High", "Q4 Highest"]
)

season_vs_band = pd.crosstab(df["Performance_Band"], df["Winter_Flag"])
print(f"\nPerformance Band × Season:\n{season_vs_band.to_string()}")

# ── GROUPBY & AGGREGATION ─────────────────────────────────────────────────────

annual = df.groupby("Year").agg(
    Total_Attendances      = ("Total_Attendances", "sum"),
    T1_Attendances         = ("T1_Attendances", "sum"),
    Avg_4hr_Performance    = ("4hr_Performance_%", "mean"),
    Min_4hr_Performance    = ("4hr_Performance_%", "min"),
    Max_4hr_Performance    = ("4hr_Performance_%", "max"),
    Total_Emergency_Admits = ("Total_Emergency_Admissions", "sum"),
    Total_Over12h          = ("Over12h_Admit", "sum"),
    Unique_Quarters        = ("Quarter", "nunique"),
    Months                 = ("Period", "count")
).round(2)

print(f"\nAnnual Summary:\n{annual.to_string()}")

fy_summary = df.groupby("Financial_Year").agg(
    Total_Attendances  = ("Total_Attendances", "sum"),
    Avg_Performance    = ("4hr_Performance_%", "mean"),
    Total_12h_Breaches = ("Over12h_Admit", "sum"),
    Min_Performance    = ("4hr_Performance_%", "min"),
    Max_Performance    = ("4hr_Performance_%", "max"),
).round(2)
print(f"\nFinancial Year Summary:\n{fy_summary.to_string()}")

fy_q = df.groupby(["Financial_Year", "Quarter"]).agg(
    Avg_Performance   = ("4hr_Performance_%", "mean"),
    Total_Attendances = ("Total_Attendances", "sum")
).round(2)
print(f"\nFinancial Year × Quarter (last 8 rows):\n{fy_q.tail(8).to_string()}")

seasonal = df.groupby("Winter_Flag").agg(
    Avg_Performance   = ("4hr_Performance_%", "mean"),
    Total_Attendances = ("Total_Attendances", "sum"),
    Months            = ("Period", "count")
).round(2)
print(f"\nWinter vs Non-Winter:\n{seasonal.to_string()}")

# ── TIME SERIES ───────────────────────────────────────────────────────────────

df_ts = df.set_index("Period")[["4hr_Performance_%", "Total_Attendances"]].copy()

df_ts["Rolling_3M"]  = df_ts["4hr_Performance_%"].rolling(window=3,  min_periods=1).mean().round(2)
df_ts["Rolling_12M"] = df_ts["4hr_Performance_%"].rolling(window=12, min_periods=1).mean().round(2)
df_ts["Rolling_Std"] = df_ts["4hr_Performance_%"].rolling(window=6,  min_periods=1).std().round(3)
df_ts["MoM_Change"]  = (df_ts["4hr_Performance_%"] - df_ts["4hr_Performance_%"].shift(1)).round(3)
df_ts["YoY_Change"]  = (df_ts["4hr_Performance_%"] - df_ts["4hr_Performance_%"].shift(12)).round(3)

print(f"\nPerformance trend — last 12 months:")
print(df_ts[["4hr_Performance_%","Rolling_3M","Rolling_12M","MoM_Change","YoY_Change"]].tail(12).to_string())

seasonal_m = df.groupby("Month_Name")["4hr_Performance_%"].mean().round(2)
month_order = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
seasonal_m  = seasonal_m.reindex([m for m in month_order if m in seasonal_m.index])
print(f"\nAverage performance by calendar month:\n{seasonal_m.to_string()}")
print(f"Best month : {seasonal_m.idxmax()} ({seasonal_m.max():.2f}%)")
print(f"Worst month: {seasonal_m.idxmin()} ({seasonal_m.min():.2f}%)")

df_ts = df_ts.reset_index()

# ── RANKING & SORTING ─────────────────────────────────────────────────────────

df["Performance_Rank"] = df["4hr_Performance_%"].rank(ascending=False).astype(int)
df["Performance_Pct"]  = df["4hr_Performance_%"].rank(pct=True).mul(100).round(1)

print(f"\nTop 5 best months:")
print(df.nlargest(5, "4hr_Performance_%")[["Period","4hr_Performance_%","Performance_Rank"]].to_string())

print(f"\nTop 5 worst months:")
print(df.nsmallest(5, "4hr_Performance_%")[["Period","4hr_Performance_%","Performance_Rank"]].to_string())

print(f"\nSorted by Financial Year asc, Performance desc:")
print(df.sort_values(["Financial_Year","4hr_Performance_%"], ascending=[True,False])[
    ["Financial_Year","Period","4hr_Performance_%"]].head(6).to_string())

# ── APPLY, LAMBDA & MAP ───────────────────────────────────────────────────────

def rag_status(p):
    if p >= 95:   return "GREEN"
    elif p >= 90: return "AMBER"
    else:         return "RED"

df["RAG"]             = df["4hr_Performance_%"].apply(rag_status)
df["Attend_Millions"] = df["Total_Attendances"].apply(lambda x: round(x / 1_000_000, 3))
df["FY_Decade"]       = df["Financial_Year"].apply(
    lambda fy: "2010s" if int(fy[:4]) < 2020 else "2020s"
)

q_map = {1: "Q1 Apr-Jun", 2: "Q2 Jul-Sep", 3: "Q3 Oct-Dec", 4: "Q4 Jan-Mar"}
df["Quarter_Label"] = df["Quarter"].map(q_map)

df["Pressure_Index"] = df.apply(
    lambda row: round(
        (100 - row["4hr_Performance_%"]) * 0.5
        + row["T1_Share_%"] * 0.3
        + min(row["Over12h_per_1000_T1"] * 10, 20) * 0.2,
        2
    ),
    axis=1
)

print(f"\nRAG counts:\n{df['RAG'].value_counts().to_string()}")
print(f"\nRAG proportions:\n{df['RAG'].value_counts(normalize=True).mul(100).round(1).astype(str).add('%').to_string()}")
print(f"\nRAG value_counts(dropna=False):\n{df['RAG'].value_counts(dropna=False).to_string()}")
print(f"\nTotal_Attendances value_counts(bins=4):\n{df['Total_Attendances'].value_counts(bins=4, sort=False).to_string()}")
print(f"\nPerformance Grade proportions:\n{df['Performance_Grade'].value_counts(normalize=True).mul(100).round(1).to_string()}")
print(f"\nHighest pressure months:\n{df.nlargest(5,'Pressure_Index')[['Period','4hr_Performance_%','Pressure_Index']].to_string()}")

# ── PIVOT TABLES ──────────────────────────────────────────────────────────────

pivot = df.pivot_table(
    values="4hr_Performance_%",
    index="Year",
    columns="Quarter",
    aggfunc="mean"
).round(2)
pivot.columns    = [f"Q{c}" for c in pivot.columns]
pivot["Annual_Avg"] = pivot.mean(axis=1).round(2)
print(f"\nYear × Quarter 4hr Performance:\n{pivot.to_string()}")

pivot_multi = df.pivot_table(
    values="Total_Attendances",
    index="Financial_Year",
    columns="Winter_Flag",
    aggfunc=["sum","mean"]
).round(0)
print(f"\nPivot multi-aggfunc (Attendances, Winter vs Non-Winter):\n{pivot_multi.to_string()}")

stacked   = pivot[["Q1","Q2","Q3","Q4"]].stack()
unstacked = stacked.unstack()
print(f"\nstack()   shape: {stacked.shape}")
print(f"unstack() shape: {unstacked.shape}")
print(f"stack() first 8:\n{stacked.head(8).to_string()}")

# ── CONCAT & MERGING ──────────────────────────────────────────────────────────

pre_covid  = df[df["Period"] < "2020-03-01"].copy()
post_covid = df[df["Period"] >= "2020-03-01"].copy()
pre_covid["Era"]  = "Pre-COVID"
post_covid["Era"] = "Post-COVID"

df_era = pd.concat([pre_covid, post_covid], ignore_index=True)

# Add Era to main df for later use
df["Era"] = df["Period"].apply(
    lambda x: "Pre-COVID" if x < pd.Timestamp("2020-03-01") else "Post-COVID"
)
print(f"\npd.concat() — Pre: {len(pre_covid)}, Post: {len(post_covid)}, Total: {len(df_era)}")

era_comp = df_era.groupby("Era").agg(
    Avg_Performance   = ("4hr_Performance_%", "mean"),
    Total_Attendances = ("Total_Attendances", "sum"),
    Months            = ("Period", "count")
).round(2)
print(f"\nEra comparison:\n{era_comp.to_string()}")

# Merge monthly seasonal benchmark back onto main dataset
benchmark    = df.groupby("Month")["4hr_Performance_%"].mean().reset_index()
benchmark.columns = ["Month","Monthly_Benchmark_%"]
df_bench     = df.merge(benchmark, on="Month", how="left")
df_bench["vs_Benchmark"] = (df_bench["4hr_Performance_%"] - df_bench["Monthly_Benchmark_%"]).round(2)
print(f"\nVs seasonal benchmark (last 6 months):\n{df_bench[['Period','4hr_Performance_%','Monthly_Benchmark_%','vs_Benchmark']].tail(6).to_string()}")

# Inner merge — post-COVID months only, joined with benchmark
df_inner = df[df["Era"] == "Post-COVID"].merge(benchmark, on="Month", how="inner")
print(f"\nInner merge result: {len(df_inner)} rows")

# ── MELT & SAMPLE ─────────────────────────────────────────────────────────────

wide = df.groupby("Year")[["T1_Attendances","T2_Attendances","T3_Attendances"]].sum().reset_index()
long = wide.melt(
    id_vars="Year",
    value_vars=["T1_Attendances","T2_Attendances","T3_Attendances"],
    var_name="AE_Type",
    value_name="Attendances"
)
long["AE_Type"] = long["AE_Type"].str.replace("_Attendances","")
print(f"\nWide format (before melt):\n{wide.tail(3).to_string()}")
print(f"\nLong format (after melt):\n{long.sort_values(['Year','AE_Type']).tail(9).to_string()}")

sample = df.sample(n=6, random_state=42)
print(f"\nRandom sample (n=6):\n{sample[['Period','4hr_Performance_%','Total_Attendances']].to_string()}")

# ── CORRELATION & COVARIANCE ──────────────────────────────────────────────────

num_cols = ["T1_Attendances","Total_Attendances","4hr_Performance_%",
            "Emergency_Admission_Rate_%","Over12h_per_1000_T1","T1_Share_%"]
corr = df[num_cols].corr().round(3)
print(f"\nCorrelation matrix:\n{corr.to_string()}")

t1_share  = df["T1_Share_%"].values
perf_vals = df["4hr_Performance_%"].values
r         = np.corrcoef(t1_share, perf_vals)[0, 1]
cov       = np.cov(t1_share, perf_vals)
print(f"\nnp.corrcoef() — T1 share vs 4hr performance: r = {r:.3f}")
print(f"np.cov():\n{np.round(cov, 4)}")

# Z-score to surface statistically unusual months
perf_z               = (perf_vals - np.mean(perf_vals)) / np.std(perf_vals)
df["Performance_Z"]  = np.round(perf_z, 3)
outliers             = df[np.abs(perf_z) > 2]
print(f"\nStatistical outliers (|z| > 2): {len(outliers)} months")
print(outliers[["Period","4hr_Performance_%","Performance_Z"]].to_string())

# ── MANUAL DATAFRAME & SERIES CREATION ───────────────────────────────────────

# Build a reference table comparing NHS targets with actual dataset averages
nhs_benchmarks = pd.DataFrame({
    "Metric"     : ["4hr Performance (all)", "4hr Performance (T1 only)",
                    "12hr breaches per 1000 T1", "Emergency Admission Rate"],
    "NHS_Target" : [95.0, 95.0, 0.0, None],
    "Dataset_Avg": [
        round(df["4hr_Performance_%"].mean(), 2),
        round(df["4hr_Performance_T1_%"].mean(), 2),
        round(df["Over12h_per_1000_T1"].mean(), 3),
        round(df["Emergency_Admission_Rate_%"].mean(), 2)
    ]
})
print(f"\nNHS target vs actual:\n{nhs_benchmarks.to_string()}")

era_ranges = pd.DataFrame([
    {"Era": "Pre-COVID (2015-2020)",
     "Min_%": round(df[df["Period"] < "2020-03-01"]["4hr_Performance_%"].min(), 2),
     "Max_%": round(df[df["Period"] < "2020-03-01"]["4hr_Performance_%"].max(), 2)},
    {"Era": "COVID (2020-2021)",
     "Min_%": round(df[df["Year"].isin([2020,2021])]["4hr_Performance_%"].min(), 2),
     "Max_%": round(df[df["Year"].isin([2020,2021])]["4hr_Performance_%"].max(), 2)},
    {"Era": "Post-COVID (2022+)",
     "Min_%": round(df[df["Year"] >= 2022]["4hr_Performance_%"].min(), 2),
     "Max_%": round(df[df["Year"] >= 2022]["4hr_Performance_%"].max(), 2)},
])
print(f"\nPerformance range by era:\n{era_ranges.to_string()}")

# Build a small summary table from numpy array
summary_arr = np.array([
    [df[df["Year"]==y]["Total_Attendances"].sum(), df[df["Year"]==y]["4hr_Performance_%"].mean()]
    for y in [2022, 2023, 2024] if y in df["Year"].values
])
df_from_np = pd.DataFrame(
    np.round(summary_arr, 2),
    columns=["Total_Attendances","Avg_Performance_%"],
    index=[str(y) for y in [2022, 2023, 2024] if y in df["Year"].values]
)
print(f"\nDataFrame from numpy array:\n{df_from_np.to_string()}")

# Series of annual performance for quick trend lookup
annual_perf = pd.Series(
    df.groupby("Year")["4hr_Performance_%"].mean().round(2),
    name="Annual_4hr_Performance"
)
deviation = annual_perf - annual_perf.mean()
print(f"\nAnnual performance series:\n{annual_perf.to_string()}")
print(f"Best year  : {annual_perf.idxmax()} ({annual_perf.max():.2f}%)")
print(f"Worst year : {annual_perf.idxmin()} ({annual_perf.min():.2f}%)")
print(f"\nDeviation from overall mean:\n{deviation.round(2).to_string()}")

# ── df.info() & df.describe() ─────────────────────────────────────────────────

print("\ndf.info():")
df.info()
print(f"\ndf.describe():\n{df.describe().round(2).to_string()}")

# ── value_counts ──────────────────────────────────────────────────────────────

print(f"\nRAG value_counts():\n{df['RAG'].value_counts().to_string()}")
print(f"\nRAG value_counts(normalize=True):\n{df['RAG'].value_counts(normalize=True).mul(100).round(1).astype(str).add('%').to_string()}")
print(f"\nPerformance Band value_counts(dropna=False):\n{df['Performance_Band'].value_counts(dropna=False).to_string()}")
print(f"\nTotal_Attendances value_counts(bins=5):\n{df['Total_Attendances'].value_counts(bins=5, sort=False).to_string()}")

# ── df.where() ────────────────────────────────────────────────────────────────

perf_col   = df["4hr_Performance_%"].copy()
above90    = perf_col.where(perf_col >= 90)
perf_floor = perf_col.where(perf_col >= 90, other=90.0)

print(f"\ndf.where(perf >= 90):")
print(f"  Months kept  : {above90.notna().sum()} | mean: {above90.mean():.2f}%")
print(f"  Months masked: {above90.isna().sum()}")

print(f"\ndf.where(perf >= 90, other=90.0) — floor at 90:")
print(f"  Min value: {perf_floor.min():.2f}%")

post_covid_mask = df[["4hr_Performance_%","T1_Share_%"]].where(df["Era"] == "Post-COVID")
print(f"\nDataFrame.where() — Post-COVID only:")
print(f"  Post-COVID non-null rows: {post_covid_mask.notna().all(axis=1).sum()}")
print(f"  Pre-COVID masked rows   : {post_covid_mask.isna().all(axis=1).sum()}")

# ── df.assign() ───────────────────────────────────────────────────────────────

df_assigned = (
    df
    .assign(
        Attend_per_Month_M  = lambda x: (x["Total_Attendances"] / 1e6).round(3),
        Gap_to_Target       = lambda x: (95.0 - x["4hr_Performance_%"]).round(2),
        Above_PreCOVID_Avg  = lambda x: x["4hr_Performance_%"] > df[df["Era"]=="Pre-COVID"]["4hr_Performance_%"].mean()
    )
    .assign(
        Gap_Category = lambda x: pd.cut(
            x["Gap_to_Target"],
            bins=[-5, 0, 5, 10, 100],
            labels=["At/Above Target","0-5% Below","5-10% Below","10%+ Below"]
        )
    )
)
print(f"\nGap to 95% target:\n{df_assigned['Gap_Category'].value_counts().sort_index().to_string()}")

# ── df.eval() ─────────────────────────────────────────────────────────────────

df_eval = df.copy()
df_eval = df_eval.eval("T1_plus_T2 = T1_Attendances + T2_Attendances")
df_eval = df_eval.eval("""
    T1_Share_Recalc   = T1_Attendances / Total_Attendances * 100
    Not_Seen_Within4h = Total_Attendances - Within4h
""")
high_t1_low_perf = df_eval.eval("T1_Attendances > 1200000 and `4hr_Performance_%` < 88")
print(f"\ndf.eval() — High T1 + low performance months: {high_t1_low_perf.sum()}")
print(df_eval.loc[high_t1_low_perf, ["Period","T1_Attendances","4hr_Performance_%"]].to_string())

# ── df.pipe() ─────────────────────────────────────────────────────────────────

def parse_and_filter(df, start_year=2019):
    df = df.copy()
    df["Period"] = pd.to_datetime(df["Period"])
    return df[df["Period"].dt.year >= start_year].reset_index(drop=True)

def add_time_features(df):
    df["Year"]  = df["Period"].dt.year
    df["Month"] = df["Period"].dt.month
    df["Financial_Year"] = df["Period"].apply(
        lambda x: f"{x.year}/{str(x.year+1)[2:]}" if x.month >= 4
        else f"{x.year-1}/{str(x.year)[2:]}"
    )
    return df

def compute_kpis(df):
    df["4hr_Performance_%"] = np.round(df["Pct_Within4h_All"] * 100, 2)
    df["T1_Share_%"]        = np.round(df["T1_Attendances"] / df["Total_Attendances"] * 100, 2)
    return df

def apply_rag(df):
    df["RAG"] = pd.cut(
        df["4hr_Performance_%"],
        bins=[0, 90, 95, 100],
        labels=["RED","AMBER","GREEN"]
    )
    return df

def flag_winter(df):
    df["Is_Winter"] = df["Month"].isin([11, 12, 1, 2, 3])
    return df

def filter_below(df, threshold):
    return df[df["4hr_Performance_%"] < threshold]

df_pipe = (
    df_act.merge(df_perf, on="Period", how="inner")
    .pipe(parse_and_filter, start_year=2019)
    .pipe(add_time_features)
    .pipe(compute_kpis)
    .pipe(apply_rag)
    .pipe(flag_winter)
)

below85 = df_pipe.pipe(filter_below, threshold=85)
print(f"\npipe() — 2019 onwards, below 85%: {len(below85)} months")
print(df_pipe[["Period","4hr_Performance_%","RAG","Is_Winter"]].head(5).to_string())

# ── MULTIINDEX ────────────────────────────────────────────────────────────────

mi = df.groupby(["Financial_Year","Quarter"]).agg(
    Avg_Performance   = ("4hr_Performance_%", "mean"),
    Total_Attendances = ("Total_Attendances", "sum")
).round(2)

print(f"\nMultiIndex groupby — index levels: {mi.index.names}")
print(f"Shape: {mi.shape}")
print(mi.tail(8).to_string())

latest_fy      = mi.index.get_level_values("Financial_Year")[-1]
latest_fy_data = mi.xs(latest_fy, level="Financial_Year")
print(f"\n.xs() — latest FY ({latest_fy}):\n{latest_fy_data.to_string()}")

mi_flat = mi.reset_index()
print(f"\nreset_index() — flattened columns: {list(mi_flat.columns)}")

tuples    = [("2022/23","Q1"),("2022/23","Q2"),("2023/24","Q1"),("2023/24","Q2"),("2024/25","Q1")]
idx       = pd.MultiIndex.from_tuples(tuples, names=["FY","Quarter"])
mi_series = pd.Series([91.2, 94.1, 88.4, 86.3, 87.9], index=idx, name="4hr_Performance_%")
print(f"\npd.MultiIndex.from_tuples():\n{mi_series.to_string()}")

# Confirm pd.read_excel works for both sheet reads
df_reread = pd.read_excel(XLS_PATH, sheet_name="Activity", engine="xlrd", header=13, nrows=3)
print(f"\npd.read_excel() re-read check: {df_reread.shape}")

# ── EXPORT ────────────────────────────────────────────────────────────────────

os.makedirs("outputs", exist_ok=True)

df.to_csv("outputs/nhs_ae_enriched.csv", index=False)
annual.to_csv("outputs/nhs_annual_summary.csv")
fy_summary.to_csv("outputs/nhs_fy_summary.csv")
pivot.to_csv("outputs/nhs_year_quarter_pivot.csv")
long.to_csv("outputs/nhs_attendance_long_format.csv", index=False)
mi_flat.to_csv("outputs/nhs_fy_quarter_multiindex.csv", index=False)

print("\nExports complete:")
for f in os.listdir("outputs"):
    size = os.path.getsize(f"outputs/{f}")
    print(f"  outputs/{f}  ({size:,} bytes)")
