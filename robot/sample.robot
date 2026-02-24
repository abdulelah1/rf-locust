*** Settings ***
Library    ../utils/CommonKeywords.py
Library    ../utils/LocustFileGeneratorKeywords.py
Resource   ../utils/EnvironmentKeywords.robot


Test Setup    Setup Load Test


*** Variables ***
${SCENARIO_NAME}    Sample Flow
${IS_SEQUENTIAL}   ${FALSE}
${STOP_ON_FAIL}    ${TRUE}


*** Test Cases ***
Sample Flow Load Test
    Init Generator    ${SCENARIO_NAME}    ${IS_SEQUENTIAL}    ${STOP_ON_FAIL}

    # Sample Post
    Add Task
    ...    name=Post Sample
    ...    method=GET
    ...    uri=/

    ${USER}    Generate Test File
    Run Load Test    ${USER}