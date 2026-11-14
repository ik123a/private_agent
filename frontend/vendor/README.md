# Local Frontend Dependencies

- Marked 18.1.2: MIT. `marked.umd.js`, matching `MARKED-LICENSE.md`.
- DOMPurify 3.4.17: Apache-2.0 OR MPL-2.0, see `DOMPURIFY-LICENSE`.
- Font Awesome Free 6.4.0: icons CC-BY-4.0, fonts SIL OFL-1.1, code MIT;
  see `fontawesome/LICENSE.txt`. Same icon version as the original frontend.

Downloaded from versioned npm artifacts via jsDelivr during development.
The application serves these files locally and makes no CDN requests.
Application changes must run browser smoke tests after dependency updates.
Version pinning is not a comprehensive dependency vulnerability audit.
