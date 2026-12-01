# AI Contribution Policy

We understand that AI tools have become commonplace when assisting with coding, testing, and documentation. However, we view AI as a tool, and not a standalone contributor. To maintain code quality and respect maintainers' time, all AI-assisted contributions must follow these rules in addition to the guidelines in our [Contributing Guide](CONTRIBUTING.md):

1. PRs, issues, and comments submitted directly by autonomous AI bots without human oversight will be closed immediately. This includes bots that are controlling your personal account and third-party bots that post comments or take action without human approval.
2. By opening a PR, you take full responsibility for the submission. You must understand every line of code, verify that it compiles and passes all tests, and take ownership for the code submitted.
3. Clearly state in your PR or issue description what role AI played in your contribution. For commits, you may choose to include `Assisted-by: ` trailers, but this is not required. Do not use `Co-Authored-By: `, only humans can hold copyright and be credited as authors.
4. You are responsible for ensuring that you have the right to contribute the code under the terms of our [license](LICENSE.md). This means all code, AI-generated or otherwise, must not plagiarize copyrighted material, violate third-party licenses, or infringe on patents.
5. AI makes it easy to generate huge and convoluted diffs. Keep PRs concise, focused on a single issue, and free of unrelated formatting changes. A human will review every single line of code submitted, so the smaller and cleaner the PR, the quicker and more likely it is to be merged.
6. Write a clear, plain-language summary of why the change is needed, and the specific SMT assembly workflow you're trying to improve/address.

This is not an "anti-AI" policy. This policy is here to ensure that maintainer time is used as effectively as possible, and the quality of the project is never sacrificed in exchange for the ease of contribution.

## Acknowledgements

We referenced these projects while writing this policy:

- [LLVM](https://llvm.org/docs/AIToolPolicy.html)
- [KiCAD](https://dev-docs.kicad.org/en/rules-guidelines/tool-generated-content/index.html)
