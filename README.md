# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                   |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|--------------------------------------- | -------: | -------: | -------: | -------: | ------: | --------: |
| src/behavioralsignals/\_\_init\_\_.py  |       11 |        0 |        0 |        0 |    100% |           |
| src/behavioralsignals/base.py          |      111 |        1 |       32 |        1 |     99% |       174 |
| src/behavioralsignals/behavioral.py    |       60 |        2 |       16 |        2 |     95% |   59, 109 |
| src/behavioralsignals/client.py        |       21 |        0 |        4 |        0 |    100% |           |
| src/behavioralsignals/configuration.py |       18 |        1 |        2 |        1 |     90% |        24 |
| src/behavioralsignals/deepfakes.py     |       91 |        4 |       20 |        4 |     93% |67, 125, 267, 325 |
| src/behavioralsignals/mcp\_server.py   |      154 |        4 |       28 |        2 |     97% |21-22, 156-\>167, 172, 335 |
| src/behavioralsignals/models.py        |      192 |       14 |       18 |        3 |     92% |106, 113-116, 138-141, 187, 191, 241, 252-253 |
| src/behavioralsignals/utils.py         |       19 |        0 |        4 |        0 |    100% |           |
| **TOTAL**                              |  **677** |   **26** |  **124** |   **13** | **95%** |           |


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