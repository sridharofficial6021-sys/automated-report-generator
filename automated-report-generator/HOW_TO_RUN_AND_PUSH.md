# Automated Report Generator: how to run and push to GitHub (Linux)

## 1. Install the basics (once per computer)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git unzip
```
(Fedora: `sudo dnf install python3 git unzip` · Arch: `sudo pacman -S python git unzip`)

## 2. Run the project

```bash
cd ~/Downloads && unzip automated-report-generator.zip && cd automated-report-generator
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m reporter.sample_data
python -m reporter --month 2026-12
xdg-open output/report_2026-12.pdf
pytest --cov
```

Run `source .venv/bin/activate` again in every new terminal.

## 3. Push to GitHub

1. On github.com (signed in as **sridharofficial6021-sys**) click **+ → New repository**, name it
   `automated-report-generator`, make it **Public**, and leave README / .gitignore / licence **unticked**.
2. In the project folder:

```bash
git config --global user.name "Sridhar Palani"
git config --global user.email "gomathisridhar0@gmail.com"
git init
git add .
git commit -m "feat: initial version of automated-report-generator"
git branch -M main
git remote add origin https://github.com/sridharofficial6021-sys/automated-report-generator.git
git push -u origin main
```

3. Sign-in: run `sudo apt install gh && gh auth login` once (easiest), or use a Personal Access Token as
   the password (GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) →
   Generate → tick `repo`). Your normal GitHub password does not work for `git push`.
4. Open the **Actions** tab and check the tests turn green. Add a description and topics under **About**,
   and pin the repository on your profile.

Later changes: `git add . && git commit -m "feat: what changed" && git push`

## 4. Before it goes on your resume

Read every file until you can explain it (`docs/decisions.md` has the interview answers), and add one
feature of your own. Interviewers ask about the code, so it must be yours to explain.
