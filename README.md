# Glimmer (Lumen Control)

Glimmer is the codename for *Lumen Control*- open source control software for Opulo's [LumenPnP] pick and place machine.

[Opulo]: https://opulo.io/
[LumenPnP]: https://github.com/opulo-inc/lumenpnp

## Repository layout

Glimmer consists of multiple parts coexisting in a big [monorepo](https://en.wikipedia.org/wiki/Monorepo), so take a moment to get familiar with the lay of the land:

- **host/** contains the host-side software that runs on the Raspberry Pi connected to the LumenPnP. It's mostly written in Python.
- **client/** contains the client-side web application. It's mostly written in TypeScript.
- **docs/** contains the documentation. It's written in Markdown and uses [MkDocs](https://www.mkdocs.org/).
- **third_party/** contains all third-party code.
- **vignettes/** contains exploratory, experimental code.

## License and contributing

Glimmer open source! However, a project with lots of parts requires some extra thought with licensing, so please take a chance to review the [LICENSE](LICENSE.md) file.

We welcome contributions! Please read our [Contributing Guide](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md).
