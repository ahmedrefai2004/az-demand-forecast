# az-demand-forecast
Predicts the hourly electricity demand for the next day in Arizona for the Salt River Project (SRP), using weather and past demand data.

## Data
- **Demand:** The hourly electricity demand for the SRP taken from the US Energy Information Administration API, 2019-2025 (61,368 hours). This includes SRP's own day ahead forecast.
- **Weather:** Hourly temperature, humidity and dew point in Phoenix taken from the Open Meteo historical archive.

## Data quality issues
- There are 20 hours with impossible demand spikes, all of them between June 2022 and July 2023.
- There are 4 hours with impossibly low demand.
- There are 243 hours with no demand value, mostly in 2019.
- Utility forecast is missing for 5188 hours with 4062 of them being in 2022.
