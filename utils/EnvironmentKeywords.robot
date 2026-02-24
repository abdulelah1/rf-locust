*** Settings ***
Library    CommonKeywords

*** Variables ***
# Required
${MAX_USERS}           10
${CSV_FILE_PATH}       ${None}

# Shape tuning
${ITERATIONS}          30

# SLA
${MIN_REQ_SEC}         ${None}
${MAX_FAIL_RATIO}      ${None}
${MIN_REQ_SEC}         ${None}

# Monitoring
${GRAFANA_URL}         ${None}
${PGHOST}              ${None}
${PGPORT}              5432
${PGPASSWORD}          ${None}
${PGUSER}              ${None}
${PGDATABASE}          postgres

# Test metadata
${TEST_NAME}           ${None}

*** Keywords ***
Setup Load Test
    [Documentation]    Load-test environment setup using CLI-provided variables
    Load Environment
    ...    max_users=${MAX_USERS}
    ...    csv_file_path=${CSV_FILE_PATH}
    ...    iterations=${ITERATIONS}
    ...    grafana_url=${GRAFANA_URL}
    ...    pghost=${PGHOST}
    ...    pgport=${PGPORT}
    ...    pgpassword=${PGPASSWORD}
    ...    pguser=${PGUSER}
    ...    test_name=${TEST_NAME}
    ...    pgdatabase=${PGDATABASE}
    ...    max_fail_ratio=${MAX_FAIL_RATIO}
    ...    min_req_sec=${MIN_REQ_SEC}
