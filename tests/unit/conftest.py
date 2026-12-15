"""A tiny gold layer as Parquet (built with DuckDB, no Spark): 2 markets, 3 customers, 2 years of sales."""

import pathlib

import duckdb
import pytest

from exec_app.catalog import TABLES

ROWS = {
    "dim_market": "select * from (values ('US','United States','North America'), ('DE','Germany','Europe')) t(CountryCode, Country, Continent)",
    "dim_customer": "select * from (values (1,'Seattle','Washington','US','United States','North America','female','Nurse','35-49'),"
                    " (2,'Austin','Texas','US','United States','North America','male','Chef','25-34'),"
                    " (3,'Berlin','Berlin','DE','Germany','Europe','female','Pilot','50-64'))"
                    " t(CustomerKey, City, State, CountryCode, Country, Continent, Gender, Occupation, AgeBand)",
    "dim_product": "select * from (values (10,'A1','Phone X','Contoso','Contoso','Black','Cell phones','Smart phones',500.0,250.0),"
                   " (11,'B1','TV Y','Fabrikam','Fabrikam','Silver','TV and Video','Televisions',900.0,600.0))"
                   " t(ProductKey, ProductCode, ProductName, Brand, Manufacturer, Color, Category, Subcategory, ListPrice, StandardCost)",
    "dim_category": "select * from (values ('Cell phones'), ('TV and Video')) t(Category)",
    "dim_store": "select * from (values (999999,'Online','--','Online',null,null,null,null,true,'Open')) "
                 "t(StoreKey, StoreName, CountryCode, Country, State, OpenDate, CloseDate, SquareMeters, IsOnline, Status)",
    "dim_date": "select d::date as Date, year(d) as Year, 'Q' || quarter(d) as Quarter, strftime(d, '%B %Y') as YearMonth, month(d) as MonthNumber,"
                " strftime(d, '%B') as Month, date_trunc('month', d)::date as MonthStart, strftime(d, '%A') as DayofWeek, dayofweek(d) < 6 as WorkingDay"
                " from range(date '2023-01-01', date '2025-01-01', interval 1 day) t(d)",
    "fact_sales": "select * from (values (1,0,date '2023-05-01',date '2023-05-03',1,999999,10,1,500.0,250.0,0.0,'USD',2,2023),"
                  " (2,0,date '2024-05-01',date '2024-05-09',2,999999,11,2,1800.0,1200.0,0.0,'USD',8,2024),"
                  " (3,0,date '2024-06-01',date '2024-06-02',3,999999,10,1,500.0,250.0,10.0,'EUR',1,2024))"
                  " t(OrderKey, LineNumber, OrderDate, DeliveryDate, CustomerKey, StoreKey, ProductKey, Quantity, SalesAmount, CostAmount,"
                  " DiscountAmount, CurrencyCode, DeliveryDays, OrderYear)",
    "fact_budget": "select * from (values ('US','Cell phones',date '2024-05-01',540.0), ('DE','Cell phones',date '2024-06-01',100.0))"
                   " t(MarketCode, Category, MonthStart, BudgetAmount)",
    "security_country": "select * from (values ('manager.us@contoso.example','US'), ('manager.de@contoso.example','DE'),"
                        " ('manager.europe@contoso.example','DE')) t(UserPrincipalName, CountryCode)",
}


@pytest.fixture(scope="session")
def gold(tmp_path_factory) -> pathlib.Path:
    root = tmp_path_factory.mktemp("gold")
    con = duckdb.connect()
    for t, q in ROWS.items():
        (root / t).mkdir()
        con.execute(f"copy ({q}) to '{(root / t / 'part-0.parquet').as_posix()}' (format parquet)")
    assert set(ROWS) >= set(TABLES)
    return root
