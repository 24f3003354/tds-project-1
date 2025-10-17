import os, httpx, time
from github import Github, GithubException
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

USERNAME = os.getenv("GITHUB_USERNAME")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
g = Github(GITHUB_TOKEN)

def find_repo(repo_name: str):
    """
    Find a repository on GitHub.
    param 
    - repo_name: The name of the repository to find.

    return
    - repo or None: The found repository object, or None if not found.
    """
    try:
        repo = g.get_repo(f"{USERNAME}/{repo_name}")
        print(f"Found repo: {repo.full_name}")
        return repo
    except GithubException as e:
        if e.status == 404:
            print(f"Repo {repo_name} not found")
            return None
        else:
            print(f"Error finding repo {repo_name}: {e}")
            return None

def create_repo_on_github(repo_name: str, description: str = ""):
    """
    Create a new repository on GitHub.
    param 
    - repo_name: The name of the repository to create.
    - description: The description of the repository to create.

    return
    - repo or None: The created repository object, or None if an error occurred.
    """
    # Check if repo already exists
    try:
        repo = g.get_repo(f"{USERNAME}/{repo_name}")
        print(f"Repo {repo_name} already exists")
        return repo
    except GithubException as e:
        if e.status == 404:
            pass
        else:
            print(f"Error checking repo {repo_name}: {e}")
            return None

    try:
        repo = g.get_user().create_repo(
            name=repo_name,
            description=description,
            private=False
        )
        print(f"Created new repo: {repo.full_name}")
        return repo
    except GithubException as e:
        print(f"Error creating repo {repo_name}: {e}")
        return None

def update_file_in_repo(repo, path: str, content, commit_message: str):
    """
    Update a file in a repository on GitHub.
    param 
    - repo: The repository object to update.
    - path: The path of the file to update.
    - content: The content to write to the file (text or bytes).
    - commit_message: The commit message to use for the update.

    return
    - True or False: True if the file was updated successfully, False otherwise.
    """
    try:
        # Try to get file to see if exists
        try:
            file = repo.get_contents(path)
            # Update existing file
            repo.update_file(
                path=path,
                message=commit_message,
                content=content,
                sha=file.sha
            )
            print(f"Updated file {path} in {repo.full_name}")
        except GithubException as e:
            # If file doesn't exist, create it
            if e.status == 404:
                repo.create_file(
                    path=path,
                    message=commit_message,
                    content=content
                )
                print(f"Created file {path} in {repo.full_name}")
            else:
                # some other error
                raise
        return True
    except Exception as e:
        print(f"Error creating/updating file {path}: {e}")
        return False

def generate_license(repo, owner_name=None):
    year = datetime.utcnow().year
    owner = owner_name or USERNAME or "Owner"
    license_content = f"""MIT License

    Copyright (c) {year} {owner}

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
    """

    update_file_in_repo(repo, "LICENSE", license_content, f"Add MIT license")

def enable_github_pages(repo_name: str, branch: str = "main"):
    """
    Enable GitHub Pages via REST API
    param 
    - repo_name: The name of the repository to enable GitHub Pages for.
    - branch: The branch to use for GitHub Pages (default: "main").

    return
    - True or False: True if GitHub Pages was enabled successfully, False otherwise.
    """
    url = f"https://api.github.com/repos/{USERNAME}/{repo_name}/pages"
    headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}
    data = {"source": {"branch": branch, "path": "/"}}
    try:
        r = httpx.post(url, headers=headers, json=data, timeout=30.0)
        time.sleep(10)
        if r.status_code in (201, 204):
            print("✅ Pages enabled for", repo_name)
            return True
        else:
            print("Pages API returned:", r.status_code, r.text)
            return False
    except Exception as e:
        print("Failed to call Pages API:", e)
        return False
