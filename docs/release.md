# Release and installation

[GitHub Release v0.1.0](https://github.com/sultan741/smartcatalog-search/releases/tag/v0.1.0) provides the wheel, source distribution, browser demo, screenshots and SHA256SUMS. GitHub also provides source archives for the tag. The release workflow checks its main commit before publication and installs the published wheel and sdist in separate environments afterwards.

Install the wheel on Python 3.11 or later:

```sh
python -m pip install 'https://github.com/sultan741/smartcatalog-search/releases/download/v0.1.0/smartcatalog_search-0.1.0-py3-none-any.whl'
```

For FastAPI, download the wheel and install it with the optional `[api]` extra, or use the documented installation from a source checkout. The default engine has no runtime dependencies.

## Browser demo

Unzip `smartcatalog-demo-v0.1.0.zip` and run `python -m http.server 8000 --bind 127.0.0.1` in the extracted directory. Open http://127.0.0.1:8000. The first search downloads pinned Pyodide from jsDelivr. Queries run in the browser against a synthetic catalog. The demo has no network connection to the production store. To host on GitHub Pages, select GitHub Actions under repository **Settings → Pages**, then run the **Public demo** workflow from `main`.

## PyPI Trusted Publishing

Create or sign into a PyPI account, verify its email and enable two-factor authentication. In the account's [Publishing settings](https://pypi.org/manage/account/publishing/), add a pending GitHub publisher for the first upload:

| Field | Value |
| --- | --- |
| PyPI project name | smartcatalog-search |
| GitHub owner | sultan741 |
| Repository | smartcatalog-search |
| Workflow | pypi.yml |
| Environment | pypi |

In GitHub, create the `pypi` environment and restrict deployments to `main`. Run **Publish to PyPI** from `main` only when authorized. The workflow verifies the published assets and requests a short-lived identity token from GitHub during publication. It does not need a repository API key. A pending publisher does not reserve the project name. [PyPI instructions](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
