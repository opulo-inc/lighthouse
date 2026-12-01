# Contributing Guide

> [!NOTE]
> Lighthouse is super early so instructions and support for new contributors is limited. Please [reach out][discord] to us before working on any major contributions.

We welcome contributions. Please take a moment to read this guide before you jump in. We also recommend taking a look at our [Code of Conduct][coc] and [AI Policy][ai-policy].

[discord]: https://discordapp.com/invite/TCwy6De
[coc]: CODE_OF_CONDUCT.md
[ai-policy]: AI_POLICY.md

## Bug reports

Please [search existing issues][search-issues] first to check that your bug hasn't already been reported, if not, go ahead and [open an issue][open-issue]. Try to answer the questions as completely as possible to help us understand and reproduce your issue. Please don't file feature requests as issues.

[search-issues]: https://github.com/opulo-inc/lumen-control/search?q=&type=Issues
[open-issue]: https://github.com/opulo-inc/lumen-control/issues

## Feature requests

Feature requests are managed via [GitHub discussions][discussions]. Please search first to see if your feature (or a similar one) has already been requested.

[discussions]: https://github.com/opulo-inc/lumen-control/discussions

> [!NOTE]
> Please don't send pull requests for new features without an associated feature request or chatting with the project members. See [guidelines](#general-guidelines).

## Minor fixes, documentation, and tests

If you're fixing something minor (like spelling issues), improving or adding documentation, or expanding test coverage, feel free to send a pull request any time. Please keep these kinds of pull requests small to make it easier for us to review and merge.

## Pull requests

- Every pull request should have an associated issue or discussion.
- You should comment on the issue or discussion and let us know you want to work on it. This helps us avoid duplicate effort.
- Try make pull requests as small and as narrow as possible. Consider breaking larger changes into multiple smaller requests.
- Be sure to update related tests or documentation.
- Ensure your changes pass our CI checks, these include code style (lint), static analysis (type checking), and automated tests.
- Be kind. Remember that a human has to review your code and humans are squishy creatures with weird brains.

## Commit & pull request messages

We don't have a strict commit message policy, but here's some rough guidelines:

- Have a brief and concise title / subject line, like `Updated simulator to draw tape outline for strip feeders`
- The body should be concise, but explanatory, and should focus on *why* this change is being made and the reasoning behind your approach.
- The bottom of the body should contain [a reference][referencing-issues] to the relevant issue or discussion, for example, `Fixes #1234` If there's related commits or PRs, reference them as well.
- Please **don't** use [conventional commits] (`feat:` and `fix:`) in your title..

[referencing-issues]: https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue
[conventional commits]: https://en.wikipedia.org/wiki/Conventional_Commits

## Repository overview

Lighthouse is a monorepo containing multiple aspects of the project:

- **`./host`** contains all the host code. This is a Python project that runs on the Raspberry Pi. Use `mise` from the host directory to view development commands.
- **`./client`** contains all of the client code. This is a TypeScript web project. Use `mise` from the client directory to view development commands.
- `./deployment` contains scripts used to deploy everything to a Raspberry Pi.
- `./datasets` contains a variety of hand-annotated datasets used for testing computer vision, import/export, and so on.
- `./third_party` contains vendored third-party dependencies

## Getting help

Reach out to us on [discord] if you want some more interactive help. Please be patient, though, as we're not always available for a real-time chat.

## Acknowledgements

We referenced these excellent resources when writing this guide:

- [KiCAD](https://github.com/KiCad/kicad-source-mirror/blob/master/CONTRIBUTING.md), including [commit message guidelines](https://dev-docs.kicad.org/en/rules-guidelines/commit/index.html)
- [LLVM](https://llvm.org/docs/Contributing.html), including [commit message guidelines](https://llvm.org/docs/DeveloperPolicy.html#commit-messages)
- [cncf](https://github.com/cncf/project-template/blob/main/CONTRIBUTING.md)
- [trpc](https://github.com/trpc/trpc/blob/main/CONTRIBUTING.md)
- [textual](https://github.com/Textualize/textual/blob/main/CONTRIBUTING.md)
