# VPS-Operations-Assistant

## Introduction
The VPS Operations Assistant is an AI-powered system designed to simplify server monitoring and management by combining automation, health monitoring, and AI-driven analysis into a single workflow. The system continuously checks important server metrics such as CPU, RAM, disk usage, running services, open ports, and logs, then uses AI to summarize the server condition, detect possible issues, and recommend safe actions through an intelligent dashboard interface. 

## Statement of Problem
Managing a VPS manually can become difficult and time-consuming because system problems may originate from services, logs, ports, memory, storage, or deployment failures, making troubleshooting complex for administrators. Most traditional monitoring systems only display raw technical data without intelligent explanations or guided actions, which slows down decision-making and increases downtime risk. 

## Project Objectives
i.	To build an automated VPS health monitoring system that continuously checks CPU, RAM, disk usage, services, ports, and logs. 

ii.	To integrate AI-powered analysis that summarizes server conditions, detects possible issues, and recommends safe actions. 

iii.	To develop a real-time web dashboard for viewing system metrics, AI insights, logs, and service status from any browser. 

iv.	To containerize and deploy the entire system using Docker for portability, scalability, and easier production deployment. 

## Workflow
i.	User asks: “Check my server health.” 

ii.	System reads CPU, RAM, disk, ports, services, and logs. 

iii.	AI summarizes what is happening. 

iv.	AI recommends one safe action. 

v.	User approves the action. 

vi.	System runs the command. 

## Tech Stack
- Cloud Server: Contabo VPS
- Integrated Development Environment: VS Code + Remote SSH
- AI Coding Tool: Claude Code CLI
- Backend: Python + FastAPI
- Frontend: HTML, CSS, JavaScript
- API Server: Uvicorn
- Automation/Agent Layer: Python scripts
- Scheduler: APScheduler
- System Monitoring: psutil
- AI Layer: OpenAI API or Anthropic API
- Environment Management: python-dotenv + .env
- Logs: Linux journalctl, systemctl, custom log files
- Containerization: Docker
- Deployment: Docker Compose
- Version Control: Git + GitHub
- Security: SSH access, environment variables, API key protection
- Access: Browser via VPS public IP and port 8000

## Project Implementation Phases
### Phase 1: VPS Development Setup
Install Node.js, Python, Git, Docker, Claude Code CLI, and connect VS Code to the VPS using Remote SSH.


•	Make a project directory, run;

```
mkdir -p projects/agentic-vps-assistant
cd projects/agentic-vps-assistant
```

•	Install Claude Code. Claude Code is Anthropic’s terminal coding agent. It can read your codebase, edit files, run commands, and ask permission before actions. Run;

```
curl -fsSL https://claude.ai/install.sh | bash
``` 

<img width="975" height="366" alt="image" src="https://github.com/user-attachments/assets/396c1606-2495-4134-9eed-3f67ed9706ba" />

•	Run the below;
```
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
```
•	Check Claude is installed. Run;
```
claude --version
```
<img width="934" height="225" alt="image" src="https://github.com/user-attachments/assets/d014d30c-dbe2-4716-8e7d-8d0db43c747c" />

•	Connect your claude account with your claude code, run the below and then approve;
```
claude 
```
<img width="927" height="610" alt="image" src="https://github.com/user-attachments/assets/c4b90b47-1acc-4f00-95bc-6bb59e9a0bff" />


•	After pasting in the browser, it would bring out a token, copy and paste it in your terminal
 <img width="975" height="504" alt="image" src="https://github.com/user-attachments/assets/400027f2-1d54-45f4-8a4c-e1f43df7d6a8" />

•	Click on claude input area and paste the below:
```
Check if Python, Git, Node.js, and Docker are installed on this VPS. Install any that are missing.
```
<img width="975" height="364" alt="image" src="https://github.com/user-attachments/assets/abbdf258-44d6-44f4-8b9b-fecf980b8fe3" />

### Phase 2: Basic Server Health Workflow
Create scripts that check CPU, RAM, disk, uptime, running services, open ports, and recent errors.

•	In your python code terminal, paste the below;
```
Create a Python script called health_check.py that checks and reports: CPU usage, RAM usage, disk usage, system uptime, running services, open ports, and recent error logs from journalctl. Save it in the current project directory.
```
<img width="975" height="334" alt="image" src="https://github.com/user-attachments/assets/829fbc55-c8f9-42a4-b983-ecbf5fbf5dbc" />

•	Type in your claude input;
```
Now create and save the health_check.py file based on that plan, then run it so I can see the output.
``` 
### Phase 3: AI Summary Layer
Send the server health report to Claude or OpenAI and generate a simple explanation plus recommended action.

•	Paste the below in the claude code terminal.
```
Create a new Python file called ai_summary.py in the current project directory.

Goal:
Build the AI Summary Layer for the Agentic VPS Operations Assistant.

Requirements:
1. Read the output from health_check.py.
2. Send the server health report to an AI model using the OpenAI API or Anthropic API.
3. Generate:
   - A simple human-readable summary of the server state
   - Possible problems detected
   - One safe recommended action
4. Save the AI response into a log file called ai_reports.log.
5. Print the summary nicely in the terminal.
6. Use environment variables for API keys from a .env file.
7. Add proper error handling for:
   - Missing API key
   - API failures
   - Empty health report
8. Keep the code modular and beginner-friendly.
9. Create a sample .env.example file.
10. Install any required Python packages automatically.

After creating the files:
- Run the script
- Show me the output
- Explain how the flow works step by step
```
<img width="975" height="374" alt="image" src="https://github.com/user-attachments/assets/a6e6c7ae-cf6e-4eec-97e2-4a0061bfb7b2" />



### Phase 4: Scheduled Health Monitoring
In Phase 4, you automate the entire health-check-and-AI-summary workflow so it runs every 30 minutes without manual intervention, turning your assistant from a reactive tool into a proactive monitoring system. This phase wires together health_check.py and ai_summary.py into a scheduled pipeline using either a Python scheduler or a Linux cron job.

•	Paste the below into your Claude Code terminal:
```
Create a new Python file called scheduler.py in the current project directory.

Goal:
Automate the Agentic VPS health monitoring pipeline to run every 30 minutes.

Requirements:
1. Import and call health_check.py and ai_summary.py in sequence.
2. Use the APScheduler library (or Python's schedule library) to run the pipeline every 30 minutes.
3. Log each run's timestamp and status to a file called scheduler.log.
4. Handle errors gracefully so a failed run does not stop the scheduler.
5. Print a confirmation message each time a cycle completes.
6. Make the script run as a background process.

After creating the file:
- Install any required packages
- Run scheduler.py
- Show me the first successful cycle output
- Confirm the next run is scheduled
``` 
<img width="975" height="322" alt="image" src="https://github.com/user-attachments/assets/3f254c8c-3614-414c-8ca9-ec783c4f46fb" />

### Phase 5: Dockerize the Application
In Phase 5, you package the entire VPS Assistant; health checks, AI summary, and scheduler into Docker containers, making the application portable, isolated, and easy to deploy or restart without touching your VPS system directly. This ensures your assistant runs consistently in any environment and survives server reboots automatically.

•	Paste this into your Claude Code terminal:
```
Dockerize the entire Agentic VPS Operations Assistant project.

Requirements:
1. Create a Dockerfile that:
   - Uses a lightweight Python base image
   - Installs all required dependencies from a requirements.txt
   - Copies health_check.py, ai_summary.py, and scheduler.py into the container
   - Runs scheduler.py as the default entry point

2. Create a docker-compose.yml that:
   - Builds and runs the assistant as a service called vps-assistant
   - Loads environment variables from the .env file
   - Mounts a logs/ volume so ai_reports.log and scheduler.log persist outside the container
   - Sets restart: always so it auto-starts on server reboot

3. Create a requirements.txt with all Python dependencies used across all scripts.

4. Add a .dockerignore file to exclude .env, __pycache__, and .git.

5. Build the Docker image and start the container with docker-compose up -d.

6. Confirm the container is running and show the first log output.

After completing:
- Show me the running container status
- Show me the live log output
- Explain how to stop, restart, and check logs
```
 <img width="975" height="342" alt="image" src="https://github.com/user-attachments/assets/dd67f97c-5c6a-46c7-b088-cbe8a097b5e2" />


### Phase 6: Build a Frontend where we can see our System Metrics
In Phase 6, you build a professional web dashboard that displays your VPS health metrics, AI summaries, and service status in real time, accessible from any browser using your VPS public IP. FastAPI serves both the API endpoints and the frontend, and it gets added to your existing Docker setup so everything runs as one unified system.


•	Paste this into your Claude Code terminal to build the backend:
```
Stop everything. Let's start fresh with Phase 6 step by step.

Step 1 only: Create dashboard.py with FastAPI that:
- Serves a single route GET / that returns "VPS Dashboard is alive"
- Has GET /api/health that runs health_check.py and returns JSON
- Has GET /api/summary that reads the latest entry from ai_reports.log and returns JSON
- Has POST /api/trigger that runs both health_check.py and ai_summary.py and returns result
- Has GET /api/logs that returns last 20 lines from ai_reports.log

Do not build the frontend yet. Do not touch docker-compose.yml yet.
Just create dashboard.py, add fastapi and uvicorn to requirements.txt, and run it with:
uvicorn dashboard:app --host 0.0.0.0 --port 8000

Confirm it is running and show the output.
``` 
<img width="975" height="516" alt="image" src="https://github.com/user-attachments/assets/fc14d39c-1ab3-4098-83ef-3e98ae795678" />

•	Paste this into your Claude Code terminal to build the frontend:
```
Create a single file called dashboard.html in the current project directory.

This is the frontend for the Agentic VPS Operations Assistant. It must look like a Fortune 500 Network Operations Center (NOC) — not a student project.

DESIGN SYSTEM:
- Font: Import "Syne" (headings) and "DM Mono" (numbers/code) from Google Fonts
- Background: #070b14 (deep space black)
- Surface cards: rgba(255,255,255,0.03) with border 1px solid rgba(255,255,255,0.07)
- Backdrop filter: blur(12px) on all cards
- Accent blue: #00d4ff
- Healthy green: #00ff88
- Warning amber: #ffaa00
- Critical red: #ff3355
- Subtle text: rgba(255,255,255,0.45)
- Background pattern: radial-gradient dots using rgba(0,212,255,0.04)

LAYOUT:
- Full viewport dark dashboard, no scrollbars on main frame
- CSS Grid: header bar fixed top, then a main grid below
- Main grid: three metric cards (CPU, RAM, DISK) on top row, then open ports card, then full-width AI panel at bottom
- Gap: 16px between all cards

HEADER BAR (fixed, full width, height 64px):
- Background: rgba(7,11,20,0.95) with backdrop blur and bottom border rgba(0,212,255,0.15)
- Left section: a small square icon (svg pulse/radar icon in #00d4ff) + "VPS Operations Center" in Syne 18px bold + hostname fetched from /api/health shown in small muted text below
- Center section: live clock — large time in DM Mono 22px #00d4ff, date below in 12px muted
- Right section: overall health badge (HEALTHY/WARNING/CRITICAL with matching color + pulsing dot) + "Last scan: X seconds ago" in muted text

METRIC CARDS (CPU, RAM, DISK) — each card:
- Glassmorphism card with subtle inner glow on top edge: box-shadow inset 0 1px 0 rgba(0,212,255,0.1)
- Top: label in 11px uppercase letter-spacing (CPU USAGE / MEMORY USAGE / DISK USAGE)
- Center: SVG circular progress ring (r=54, strokeWidth=6, 340px viewBox)
  - Background ring: rgba(255,255,255,0.06)
  - Foreground ring: animated stroke-dashoffset, color changes: <70% = #00d4ff, 70-90% = #ffaa00, >90% = #ff3355
  - Inside ring: percentage in DM Mono 36px bold, unit label below in 11px muted
- Bottom: two rows — "X.X GB used of X.X GB" and "X.X GB free" in 12px
- Micro trend badge: a small pill in bottom-right corner showing ↑ RISING / → STABLE / ↓ FALLING with matching color
- On load: ring animates from 0 to actual value over 1.2s with easeOutCubic
- Cards fade in staggered with 150ms delay each

OPEN PORTS SECTION (card below the three metric cards):
- Shows ports array from /api/health
- Header: "OPEN PORTS" label + count badge
- Flex wrap row of port badges
- Each port as a small badge: port number in DM Mono + protocol tag
- Color: #00ff88 for common safe ports (22, 80, 443), #ffaa00 for anything else

AI INTELLIGENCE PANEL (full width, bottom):
- Glowing border: 1px solid rgba(0,212,255,0.25), box-shadow 0 0 30px rgba(0,212,255,0.05)
- Header: "AI INTELLIGENCE" label + last updated time + a small animated brain/sparkle icon
- Three equal columns divided by subtle vertical lines:
  Column 1 — SYSTEM STATUS: icon (checkmark or warning), bold heading, paragraph text from AI summary
  Column 2 — DETECTED ISSUES: icon (alert triangle), bold heading, bulleted list of issues
  Column 3 — RECOMMENDED ACTION: icon (arrow/play), bold heading, the recommended action text + a "Run This Action" button
- When new AI data loads: typewriter animation on text content (character by character, 18ms per char)
- Panel glows brighter briefly when data refreshes

CONTROLS BAR (above AI panel):
- Horizontal flex bar:
  Left: "RUN HEALTH SCAN" button — bordered, #00d4ff color, hover fills with rgba(0,212,255,0.1), shows spinning loader SVG while POST /api/trigger is in flight, then flashes green on success
  Middle: "VIEW LOGS" button — opens a modal overlay
  Right: Auto-refresh toggle (styled checkbox → looks like a hardware switch) + label + countdown timer "Next scan in: 00:XX" in DM Mono

LOGS MODAL:
- Full screen overlay rgba(0,0,0,0.85) with backdrop blur
- Centered card 800px wide, max 90vh
- Header: "SYSTEM LOGS" + close button (X)
- Scrollable log list: each entry has timestamp in DM Mono #00d4ff, then log content
- Entries load from GET /api/logs
- Color-code lines: lines with "ERROR" → #ff3355, "WARNING" → #ffaa00, rest → rgba(255,255,255,0.7)
- Close on overlay click or ESC key

STATUS INDICATORS:
- Any card in warning state gets a subtle amber left border: border-left 3px solid #ffaa00
- Any card in critical state: border-left 3px solid #ff3355 + subtle red glow
- Healthy cards: default blue accent

ANIMATIONS:
- Page load: header slides down from top (0.4s), cards fade up staggered (0.3s each with 0.15s delays)
- Status dot on header: keyframe pulse scale(1)→scale(1.4)→scale(1), 2s infinite
- Ring stroke: CSS transition on stroke-dashoffset
- Refresh flash: card briefly gets background rgba(0,212,255,0.05) for 600ms then fades

JAVASCRIPT / API INTEGRATION:
- On page load: fetch /api/health and /api/summary simultaneously with Promise.all
- Parse health JSON and populate all metric cards and ports
- Parse summary JSON and populate AI panel with typewriter effect
- Auto-refresh every 60 seconds (if toggle is on) — countdown timer counts down in real time
- "Run Health Scan" calls POST /api/trigger, shows loader, on response refreshes all data
- "View Logs" calls GET /api/logs on click, renders in modal
- Overall health badge logic: if any metric >90% → CRITICAL (red), any >70% → WARNING (amber), else → HEALTHY (green)
- Handle fetch errors gracefully: show "CONNECTION ERROR" badge, do not crash

EXPECTED API RESPONSE SHAPES (code defensively against missing fields):
/api/health returns JSON like:
{
  "cpu_percent": 34.2,
  "ram": {"percent": 61.5, "used_gb": 4.9, "total_gb": 8.0, "free_gb": 3.1},
  "disk": {"percent": 44.0, "used_gb": 22.0, "total_gb": 50.0, "free_gb": 28.0},
  "uptime": "3 days, 4:22:11",
  "open_ports": [22, 80, 443, 5432, 8000],
  "hostname": "vps-prod-01"
}

/api/summary returns JSON like:
{
  "summary": "System is operating normally...",
  "issues": ["High RAM usage detected", "Port 5432 exposed"],
  "recommendation": "Consider restarting the nginx service..."
}

/api/logs returns JSON like:
{
  "logs": ["2024-01-15 10:23:44 - Health check completed", ...]
}

OUTPUT:
- Single file: dashboard.html
- All CSS in a <style> block in the <head>
- All JS in a <script> block before </body>
- No external JS frameworks — vanilla JS only
- Google Fonts loaded via @import in CSS
- No placeholder lorem ipsum — use realistic fallback values if API is unreachable (cpu: 0, ports: [], etc.)
- After creating the file, confirm it exists and show the first 30 lines
```
<img width="975" height="374" alt="image" src="https://github.com/user-attachments/assets/d946dd51-ad9a-47f9-844b-7039980fa247" />



•	Paste this into your Claude Code terminal to dockerize the app:
```
Dockerize the entire Agentic VPS Operations Assistant project.

Requirements:

1. Create a Dockerfile that:
   - Uses python:3.11-slim as the base image
   - Sets working directory to /app
   - Installs all dependencies from requirements.txt
   - Copies health_check.py, ai_summary.py, scheduler.py, dashboard.py, and dashboard.html into the container
   - Exposes port 8000
   - Runs dashboard.py as the default entry point using: uvicorn dashboard:app --host 0.0.0.0 --port 8000

2. Create a docker-compose.yml that:
   - Defines two services: vps-assistant (the scheduler) and vps-dashboard (the FastAPI frontend)
   - Both services build from the same Dockerfile
   - vps-dashboard overrides the command to run uvicorn dashboard:app --host 0.0.0.0 --port 8000
   - vps-assistant overrides the command to run python scheduler.py
   - Both services load environment variables from the .env file
   - Both services mount a shared logs/ volume so ai_reports.log and scheduler.log persist outside the containers
   - Both services set restart: always so they auto-start on server reboot
   - vps-dashboard maps port 8000:8000
   - Both services share the same network

3. Create a requirements.txt that includes all Python packages used across all scripts:
   - fastapi
   - uvicorn
   - psutil
   - anthropic (or openai depending on which API is used in ai_summary.py)
   - apscheduler
   - python-dotenv
   - requests

4. Create a .dockerignore file that excludes:
   - .env
   - __pycache__
   - .git
   - *.pyc
   - *.log

5. Create the logs/ directory if it does not exist

6. Build and start everything with:
   docker-compose up -d --build

7. After the build:
   - Run docker ps to confirm both containers are running
   - Run docker-compose logs --tail=20 vps-dashboard to show the dashboard startup logs
   - Run docker-compose logs --tail=20 vps-assistant to show the scheduler startup logs
   - Print the exact dashboard URL using the server's public IP by running: curl -s ifconfig.me
   - Show a sample of the /api/health response by running: curl -s http://localhost:8000/api/health

If any container fails to start:
   - Run docker-compose logs on the failing service
   - Identify the error
   - Fix it automatically
   - Rebuild and restart without asking for permission
```

•	Access the dashboard with the following;
```
http://YOUR_VPS_IP:8000
``` 
<img width="1071" height="567" alt="image" src="https://github.com/user-attachments/assets/38b795db-bf6d-4c32-a12f-5034b9a5e8ea" />




## Conclusion
The VPS Operations Assistant demonstrates how AI, automation, and cloud infrastructure can work together to simplify modern server management. By combining automated health monitoring, AI-powered analysis, scheduled workflows, Dockerized deployment, and a real-time operational dashboard, the system transforms traditional VPS administration into a more intelligent, proactive, and user-friendly process. This project not only improves system visibility and reduces troubleshooting time, but also provides a scalable foundation for building more advanced autonomous infrastructure management systems in the future.
