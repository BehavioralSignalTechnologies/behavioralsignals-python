# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                   |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|--------------------------------------- | -------: | -------: | -------: | -------: | ------: | --------: |
| src/behavioralsignals/\_\_init\_\_.py  |       11 |        0 |        0 |        0 |    100% |           |
| src/behavioralsignals/base.py          |      123 |        1 |       38 |        1 |     99% |       194 |
| src/behavioralsignals/behavioral.py    |       70 |        2 |       24 |        2 |     96% |   67, 131 |
| src/behavioralsignals/client.py        |       21 |        0 |        4 |        0 |    100% |           |
| src/behavioralsignals/configuration.py |       21 |        1 |        4 |        1 |     92% |        26 |
| src/behavioralsignals/deepfakes.py     |      111 |        4 |       36 |        4 |     95% |75, 147, 324, 396 |
| src/behavioralsignals/mcp\_server.py   |      157 |        4 |       28 |        2 |     97% |21-22, 175-\>186, 191, 360 |
| src/behavioralsignals/models.py        |      200 |       14 |       20 |        3 |     92% |122, 129-132, 163-166, 212, 216, 266, 277-278 |
| src/behavioralsignals/utils.py         |       19 |        0 |        4 |        0 |    100% |           |
| **TOTAL**                              |  **733** |   **26** |  **158** |   **13** | **96%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/BehavioralSignalTechnologies/behavioralsignals-python/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/BehavioralSignalTechnologies/behavioralsignals-python/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2FBehavioralSignalTechnologies%2Fbehavioralsignals-python%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.