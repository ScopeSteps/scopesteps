# ScopeSteps documentation

Docs live in the repository and change through pull requests, alongside the code they describe.

| Section                                              | Read it to learn                                                       |
| ---------------------------------------------------- | ---------------------------------------------------------------------- |
| [Product overview](product/overview.md)              | What ScopeSteps does, for whom, and what it deliberately does not do   |
| [Glossary](product/glossary.md)                      | The plain words the app uses, and their names in the code              |
| [Connecting Jira](product/jira-setup.md)             | Setting up a dedicated Jira account, its API token and renewing it     |
| [Architecture overview](architecture/overview.md)    | How the system is built: deployables, modules, data, boundaries        |
| [Architecture Decision Records](adr/README.md)       | Why significant technical decisions were made                          |
| [Roadmap and status](status/roadmap.md)              | The phases and what is done, in progress and next                      |
| [UI prototype](design/ScopeSteps-v1.html)            | The approved v1 design: layout, styling and wording, not data          |
| [Evaluations](../evals/README.md)                    | How AI quality is measured, and the latest baseline results            |
| [Agent alerts runbook](runbooks/agent-alerts.md)     | What each agent alert means, how to check it and what to do            |
| [Jira alerts runbook](runbooks/jira-alerts.md)       | What the stuck-publish alert means and what to check                   |
| [Deploy runbook](runbooks/deploy-render.md)          | Setting up Render from the Blueprint, deploying and the day-30 upgrade |
| [Auth0 branding runbook](runbooks/auth0-branding.md) | The Auth0 login page's theme, logo and text, from the app's tokens     |
| [POC evaluation](status/poc-evaluation.md)           | The held-out results, safety tests, defects and limitations            |
| [Demonstration](demo/README.md)                      | The capstone demo script: setup, what to show, live or replay          |
| [Proposals](proposals/)                              | The original project, technical and POC proposals (source material)    |

Setup and everyday commands are in the root [README](../README.md); the workflow and
architecture rules are in [CONTRIBUTING](../CONTRIBUTING.md).

When code and docs disagree, fix whichever is wrong in the same pull request.
