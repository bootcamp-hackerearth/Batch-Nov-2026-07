# W6D1 — Initial application layout

**Task:** S3-T03 (HTML5 document structure and semantic elements)  
**Commit:** 0e5332e  
**Git message:** feat: Added base layout using HTML, CSS and Bootstrap  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Created the first browser-based interface and attached it to the existing Flask application. The page established the basic dashboard shell, navigation and content area, rather than rebuilding the backend.

## 2. Why we did it

Sprint 2 was mainly API/backend work. Sprint 3 requires a usable web interface that calls those APIs. A shared layout gives future pages a consistent starting point.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `app/__init__.py` | Application factory and blueprint registration. |
| Added | `app/static/css/style.css` | Shared styles, layout and visual tokens. |
| Added | `app/static/pages/index.html` | Dashboard/base HTML page. |
| Added | `app/web/__init__.py` | Web package initialization. |
| Added | `app/web/routes.py` | Maps browser URLs to HTML pages. |

## 4. Implementation and workflow

1. Create a web Blueprint in `app/web/`.
2. Provide a GET route for the home page, serving `app/static/pages/index.html` from Flask's static folder.
3. Register the Blueprint in `create_app()`.
4. Establish semantic HTML, Bootstrap and a common CSS stylesheet.

Browser → Flask web route → HTML page → CSS and Bootstrap. Later pages can use JavaScript to call REST endpoints without changing this route pattern.

## 5. Technical concepts used

- Semantic HTML: header, navigation, main content and footer provide structure.
- Flask Blueprint: groups related routes before attaching them to the app.
- Static assets: HTML, CSS and JS are delivered to the browser; business logic remains on the server.
- CSS variables and Bootstrap provide reusable presentation rules.

## 6. Testing and validation

The home route was checked in the browser/Flask routes. Later smoke testing returned HTTP 200 for `/`. This note does not claim an independently measured accessibility score.

## 7. Limitations and follow-up

The initial shell did not implement all functional pages. It was subsequently revised to match the team's common design; that revision has a separate note.



## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 0e5332e
git show 0e5332e
```
