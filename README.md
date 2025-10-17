# An Application that build, deploy and update an application

### Application is live on `https://someurl.com`
### API endpoints is `https://someurl.com/main-api`

## How to use

1. Send a POST request to `https://someurl.com/main-api` with the following JSON payload:
   ```json
   {
    "email": "student@example.com",

    "secret": "...",

    "task": "captcha-solver-...",

    "round": 1,

    "nonce": "ab12-...",

    "brief": "Create a captcha solver that handles ?url=https://.../image.png. Default to attached sample.",

    "checks": [
        "Repo has MIT license"
        "README.md is professional",
        "Page displays captcha URL passed at ?url=...",
        "Page displays solved captcha text within 15 seconds",
    ],

    "evaluation_url": "https://example.com/notify",

    "attachments": [{ "name": "sample.png", "url": "data:image/png;base64,iVBORw..." }]
    }
   ```
2. If email and secret are valid, you will get a response with status code 200 and a JSON payload like this:
   ```json
   {
    "status": "accepted",
    "note": "processing round 1"
   }
   ```
3. Our application will process the request in the background. It will
   - Use LLMs to generate minimal app
   - Create a repo & push the app to GitHub
   - Enable GitHub Pages

4. Once the processing is done, our application will send a POST request to the `evaluation_url` with the following JSON payload:
   ```json
   {
    "email": "student@example.com",
    "task": "captcha-solver-...",
    "round": 1,
    "nonce": "ab12-...",
    "repo_url": "https://github.com/student/captcha-solver-...",
    "commit_sha": "123...",
    "pages_url": "https://student.github.io/captcha-solver-.../"
   }
   ```



---


## How to run this application locally

1. Create a virtual environment:
   ```bash
   python3 -m venv venv # for linux / mac
   source venv/bin/activate  
   
   python -m venv venv  # for windows
   venv\Scripts\activate    
   ```

2. Install all requirements:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables according to the `.env.example` file.

4. Start the development server:
   ```bash
   uvicorn app.main:app --reload
   ```

The API will be available at `http://127.0.0.1:8000`.
