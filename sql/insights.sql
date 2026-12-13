-- Public Transportation Data Analysis: executable SQLite insight queries.
-- Run clean_data.py first to create the row-level data and aggregate tables.
-- Execute with: python run_insights.py

-- 1. Daily passenger-load trend
SELECT operating_date,
       observation_count AS passenger_observations,
       ROUND(avg_passengers, 2) AS avg_passengers,
       flagged_outliers
FROM daily_summary
ORDER BY operating_date;

-- 2. Busy hours by average passenger load
SELECT operating_hour,
       observation_count AS passenger_observations,
       ROUND(avg_passengers, 2) AS avg_passengers
FROM hourly_summary
ORDER BY avg_passengers DESC;

-- 3. Lines with the highest average passenger load (minimum sample size)
SELECT line_id,
       observation_count AS passenger_observations,
       ROUND(avg_passengers, 2) AS avg_passengers,
       ROUND(avg_load_pct, 2) AS avg_capacity_utilization_pct
FROM line_summary
WHERE observation_count >= 1000
ORDER BY avg_passengers DESC
LIMIT 10;

-- 4. Stops with the highest average passenger load (minimum sample size)
SELECT stop_id,
       observation_count AS passenger_observations,
       ROUND(avg_passengers, 2) AS avg_passengers
FROM stop_summary
WHERE observation_count >= 1000
ORDER BY avg_passengers DESC
LIMIT 10;

-- 5. Compare passenger load and capacity utilization by direction
SELECT trip_direction,
       observation_count AS passenger_observations,
       ROUND(avg_passengers, 2) AS avg_passengers,
       ROUND(avg_load_pct, 2) AS avg_capacity_utilization_pct
FROM direction_summary
ORDER BY trip_direction;

-- 6. Operating days with the most high passenger-load outliers
SELECT operating_date,
       flagged_outliers,
       capacity_exceedances
FROM daily_summary
ORDER BY flagged_outliers DESC
LIMIT 10;
