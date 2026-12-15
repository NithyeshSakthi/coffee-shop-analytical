$env:SNOWFLAKE_ACCOUNT = "JNMZCWB-CG05617"
$env:SNOWFLAKE_USER = "DBT_DEV_NSAKTHI"
$env:SNOWFLAKE_PRIVATE_KEY_PATH = "D:\2026job\DBT\coffee-shop-analytics\include\keys\me.p8"
$env:DBT_DEV_SCHEMA = "DBT_NSAKTHI"
$env:SNOWFLAKE_LOADER_USER = "LOADER_SVC"
$env:SNOWFLAKE_LOADER_PRIVATE_KEY_PATH = "D:\2026job\DBT\coffee-shop-analytics\include\keys\loader_svc.p8"
Remove-Item Env:SNOWFLAKE_PRIVATE_KEY_PASSPHRASE -ErrorAction SilentlyContinue
Remove-Item Env:SNOWFLAKE_LOADER_PRIVATE_KEY_PASSPHRASE -ErrorAction SilentlyContinue
Set-Location D:\2026job\DBT\coffee-shop-analytics\dbt\coffee_shop