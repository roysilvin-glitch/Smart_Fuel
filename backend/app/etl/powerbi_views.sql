-- powerbi_views.sql
-- Create optimized views for Power BI reporting

-- 1. Daily Prices with City Geography
-- Denormalizes fuel prices with geographic coordinates and tax tiers for easy mapping
CREATE OR REPLACE VIEW powerbi_daily_prices AS
SELECT 
    fp.id,
    fp.city,
    fp.state,
    fp.fuel_type,
    fp.price,
    fp.recorded_date,
    cc.latitude,
    cc.longitude,
    EXTRACT(MONTH FROM fp.recorded_date) as month_num,
    EXTRACT(YEAR FROM fp.recorded_date) as year_num
FROM 
    fuel_prices fp
LEFT JOIN 
    city_coordinates cc ON fp.city = cc.city;

-- 2. Vehicle Reference 
CREATE OR REPLACE VIEW powerbi_vehicles AS
SELECT 
    id,
    name,
    fuel_type,
    avg_mileage_kmpl
FROM 
    vehicles;

-- 3. Route Distances
CREATE OR REPLACE VIEW powerbi_routes AS
SELECT 
    id,
    origin,
    destination,
    distance_km
FROM 
    routes;
