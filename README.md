# CPU Scheduling + Deadlock Detection & Recovery (ENCS3390 Project 2)

This project simulates a **single-core CPU scheduling system** with:
- **Priority scheduling (Non-Preemptive)**  
- **Round Robin** when multiple ready processes have the **same priority**
- **I/O bursts simulation**
- **Resource request/release**
- **Deadlock detection** using a dependency (wait-for) graph
- **Deadlock recovery** by terminating a selected waiting process
- Final output includes:
  - Gantt chart (raw + merged)
  - Waiting time and turnaround time per process + averages
  - Deadlock states and the recovery actions taken

Based on the ENCS3390 Programming Task 2 description. :contentReference[oaicite:1]{index=1}

---

## Team
- Hamed Musleh — 1221036  
- Yahya Salah — 1221858  

---

## Features

### 1) Scheduling Logic
- Processes arrive over time and enter the **Ready Queue**.
- The Ready Queue is ordered primarily by arrival-time handling, and:
  - If the next ready process has the **same priority** as the current one → **Round Robin** is used with user-defined quantum.
  - Otherwise → **Non-Preemptive Priority Scheduling** continues execution until the current burst completes or the process blocks (I/O/resource).

### 2) I/O Simulation
- If a process reaches an `IO{N}` burst, it is moved to the **Waiting Queue** until its I/O completes.
- Multiple processes can perform I/O simultaneously. :contentReference[oaicite:2]{index=2}

### 3) Resource Management
- Resources are defined as single-instance resources (e.g., `R[1]`, `R[2]`, ...).
- A request `R[n]`:
  - If available → allocated to the process.
  - If not available → process moves to the Waiting Queue.
- A release `F[n]` frees the corresponding resource `R[n]`.

### 4) Deadlock Detection & Recovery
- When multiple processes are blocked on resource requests, the code builds a **dependency graph**:
  - Resource → Process edges for allocation
  - Process → Resource edges for requests
- Cycle detection is used to detect deadlock.
- Recovery strategy:
  - Selects a deadlocked waiting process (based on priority rule in code),
  - Terminates it,
  - Frees its held resources,
  - Tries to move other waiting processes back to Ready if their resources become available.

---

## Input File Format (`input.txt`)
Each process line:
[PID] [Arrival Time] [Priority] [Sequence of CPU and IO bursts]
0 0 1 CPU {R[1], 50, F[1]}
1 5 1 CPU {20} IO{30} CPU{20, R[2], 30, F[2], 10}


Notes:
- Each process must start and end with a CPU burst. :contentReference[oaicite:4]{index=4}
- CPU bursts may include:
  - numbers (CPU time)
  - `R[n]` resource request
  - `F[n]` resource release
- I/O burst format:
  - `IO{N}`

---

## How to Run
1) Put the input file in the same directory as the script and name it:
   - `input.txt`

2) Run:
```bash```
python main.py

4) Enter the Round Robin quantum when prompted:
- Must be > 0

## Output

The program prints:
- Current simulation time and queue states
- Raw Gantt chart table
- Merged Gantt chart timeline
- Deadlock report, including:
  - Deadlocked processes
  - Time when the deadlock occurred
  - Process(es) terminated to recover
- Waiting time and turnaround time for each process
- Average waiting time and average turnaround time

---

## Known Issue (Small Timing Bug)

There is a **small timing issue** when a process returns from the **Waiting Queue** to the **Ready Queue**, especially after **I/O completion**.

In some cases, the time stored or updated for waiting processes (the *last checked / wake-up time* field inside `waitQueue`) is not perfectly aligned with the global simulation `counter`.  
This may cause a process to re-enter the Ready Queue **slightly earlier or later than expected**, depending on the scenario.

This behavior can be observed more clearly with inputs similar to:

```txt```
PID Arrival Time Priority Sequence of CPU and IO bursts
0 0 1 CPU {R[1], 50, F[1]}
1 5 1 CPU {20} IO{30} CPU{20, R[2], 30, F[2], 10}
0 2 1 CPU {R[1], 50, F[1]}

The overall scheduling order remains correct, but the exact timestamp at which a process moves from the Waiting Queue back to the Ready Queue may require further adjustment.
