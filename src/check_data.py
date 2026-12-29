import pandas as pd

df = pd.read_csv("data/raw/demand_SRP.csv", parse_dates=["period"])

print("Demand above 10,000 MW:")
print(df[df["demand_mw"] > 10000])

print("\nDemand below 2,000 MW:")
print(df[df["demand_mw"] < 2000])

print("\nForecast values equal to 0:", (df["utility_forecast_mw"] == 0).sum())

print("\nEmpty values by year:")
print(df[["demand_mw", "utility_forecast_mw"]].isna().groupby(df["period"].dt.year).sum())
