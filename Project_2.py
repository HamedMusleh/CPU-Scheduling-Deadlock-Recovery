import re
import sys
import copy
from collections import defaultdict
Flag = 0
deadlock = []
Terminate = []
Deadlock_at = []
# Name : Hamed Musleh , Id : 1221036
# Name : Yahya Salah  , Id : 1221858

def detect_and_recover_deadlock(allocation, resources_dict, waitQueue,readyQueue, BackUp_processes, processes,counter):

    # Determine available resources
    available = {resource for resource, is_available in resources_dict.items() if is_available}

    # Build a dependency graph
    graph = {}
    terminated_process = None
    # Add resource -> process (allocation edge)
    for resource, process in allocation.items():
        if process:
            graph.setdefault(resource, []).append(process)

    # Add process -> resource (request edge)
    for item in waitQueue:
        pid, _, _, bursts, _ = item
        requests = [res for res in bursts if isinstance(res, str) and res.startswith("R")]
        graph.setdefault(f"P{pid}", []).extend(requests)

    print(f"Dependency graph: {graph}")

    # Detect cycles in the graph
    def has_cycle(graph):
        visited = set()
        stack = set()

        def visit(node):
            if node in stack:  # Cycle detected
                return True
            if node in visited:  # Already processed
                return False
            visited.add(node)
            stack.add(node)

            for neighbor in graph.get(node, []):
                if visit(neighbor):
                    return True

            stack.remove(node)
            return False

        # Check for cycles starting from each node
        for node in graph:
            if visit(node):
                return True
        return False


    if not has_cycle(graph):
        print("No deadlock detected.")
        return (allocation, resources_dict, waitQueue,readyQueue,BackUp_processes,processes)

    deadlocked_processes = [node for node in graph if node.startswith("P")]
    print(f"Deadlocked processes: {deadlocked_processes}")
    deadlock.append(deadlocked_processes)
    Deadlock_at.append(counter)
    #Terminate one or more processes to break the cycle
    waiting_deadlocked_processes = [
        (pid, priority) for pid, arrival_time, priority, bursts, total_time in waitQueue if
        f'P{pid}' in deadlocked_processes
    ]
    if waiting_deadlocked_processes:
        # Find the process with the minimum priority
        process_to_terminate = max(waiting_deadlocked_processes,
                                   key=lambda p: p[1])  # Select the one with the smallest priority
        pid = process_to_terminate[0]  # Extract the first number (PID)
        terminated_process = f"P{pid}"  # Format as "P{pid}"
        print(f"Terminating process: {terminated_process}")
        Terminate.append(terminated_process)


    print(f"Terminated process: {terminated_process}")
    # Update the allocation and resource dictionary after terminating the process
    for resource, process in allocation.items():
        if process == str(terminated_process):
            # Free the resource
            print(allocation)
            resources_dict[resource] = True  # Mark the resource as available
            allocation[resource] = None  # Remove the allocation of that resource
            print(f"Resource {resource} freed.",allocation,sep="\n")

            # Remove the process from the waiting queue
            for i in waitQueue:
                if f'P{i[0]}' == terminated_process:
                    for j in BackUp_processes:
                        if j[0] == i[0]:
                            readyQueue.append(j)
                    waitQueue.remove(i)
                    break

    # Re-attempt resource allocation for remaining processes
    for item in waitQueue:
        pid, _, _, bursts, _ = item
        # Extract resource requests from bursts
        process_requests = [res for res in bursts if isinstance(res, str) and res.startswith("R")]

        if all(resource in resources_dict and resources_dict[resource] for resource in process_requests):
            # If all resources are available, mark them as available (True)
            for resource in process_requests:
                resources_dict[resource] = True  # Mark as available (already true in this case)


            # Remove the process from the waiting queue and move it to the ready queue
            pid, arrival, priority, cpu_bursts, _ = waitQueue.pop(0)
            print(f"Process {pid} is ready for execution.")
            readyQueue.append((pid, arrival, priority, cpu_bursts))

        else:
            print(f"Process {pid} is still waiting for resources: {process_requests}")

    return (allocation, resources_dict, waitQueue,readyQueue,BackUp_processes,processes)



def round_robin(quantum, readyQueue, waitQueue, ganttChartData, counter, resources_dict,allocation,burst_process_sum):
    i = 0
    Quantum = quantum
    process = readyQueue.pop(0)
    pid, arrival, priority, cpu_burst = process

    if not cpu_burst:
        return counter

    # Process the first CPU burst in the list
    while cpu_burst and i != Quantum :
        burst = cpu_burst[0]

        # Match "R[n]" format
        if isinstance(burst, str) and re.match(r"^R\[\d+\]$", burst):
            resource_key = burst  # The resource name is directly "R[n]"
            if resources_dict.get(resource_key, 0):  # Check if the resource condition is true
                resources_dict[resource_key] = False  # Update the value in the dictionary to False
                allocation[str(resource_key)] = 'P' + str(pid)
                cpu_burst.pop(0)  # Remove R[n] from the list
                continue

            else:
                # Add process to the wait queue along with the resource key it's waiting for
                pid, arrival, priority, cpu_burst = process
                waitQueue.append((pid, arrival, priority, cpu_burst, counter))
                result = [item for item in cpu_burst if re.match(r'^\d+$', item)]
                total_sum = sum(int(item) for item in result)
                break


        # Match "F[n]" format
        elif isinstance(burst, str) and re.match(r"^F\[\d+\]$", burst):
            resource_key = "R" + burst[1:]  # Convert F[n] to R[n] key
            resources_dict[resource_key] = True  # Mark the resource as available
            cpu_burst.pop(0)  # Remove F[n] from the list
            if cpu_burst == []:
                break
            continue

        # Match "IO{N}" format
        elif isinstance(burst, str) and re.match(r"^IO\{\d+\}$", burst):
            io_time = int(burst[3:-1])  # Extract N from "IO{N}"
            pid, arrival, priority, cpu_burst = process
            waitQueue.append((pid,arrival,priority,cpu_burst , counter + io_time - quantum))
            break

        # Match numeric bursts
        elif isinstance(burst, (int, str)) and re.match(r"^\d+$", str(burst)):
            burst_time = min(int(burst), quantum)  # Execute for min(burst, quantum)
            burst_process_sum.append(("P" + str(pid), burst_time))
            i = i + burst_time
            ganttChartData.append((counter, f"P{pid}", counter + burst_time))
            counter += burst_time
            burst = int(burst) - burst_time
            newburst = burst
            if i == Quantum:
                if burst != 0:
                    cpu_burst[0]= str(newburst)
                    pid, arrival, priority, cpu_burst = process
                    readyQueue.insert(0,process)
                    break
            if i < Quantum:
                quantum = quantum - i
                cpu_burst.pop(0)
                continue
            cpu_burst.pop(0)  # Remove the completed burst
            if cpu_burst == []:
                for k in readyQueue:
                    if k[0] == pid:
                        readyQueue.remove(k)
                break
            readyQueue.insert(0,process)  # Reinsert process to ready queue
            break
        cpu_burst[0] = str(burst)  # Update the burst with the remaining time
        if cpu_burst[0] == "0":
            cpu_burst.pop(0)
        process = pid, arrival, priority, cpu_burst
        continue
    if not cpu_burst:  # Equivalent to checking if cpu_bursts == []
        print(f"Process has no CPU bursts left. Removing from the ready queue.")

    return counter



# Non-preemptive Priority Scheduling
def nonPreemptivePriority(file_path,BackUp_processes):
    # Ask the user for quantum
    quantum = int(input("Enter the quantum (must be greater than 0): "))
    if quantum <= 0:
        print("Error: Quantum must be greater than 0.")
        sys.exit(1)

    # Declaring variables
    readyQueue = []
    waitQueue = []
    ganttChartData = []
    counter = 0  # Time counter
    resources_dict = {}
    allocation = {}
    number_of_Processor = 0
    Arrival_Time_list = []
    burst_process_sum = []
    # Read and parse processes from the file
    processes = []
    with open(file_path, 'r') as file:
        lines = file.readlines()
        for line in lines[1:]:  # Skip the header row
            parts = line.split()
            pid = int(parts[0])
            arrival = int(parts[1])
            priority = int(parts[2])
            bursts = ' '.join(parts[3:])
            number_of_Processor = number_of_Processor + 1
            Arrival_Time_list.append((f"P{pid}",arrival))
            # Remove 'CPU' from the bursts string but retain 'R[n]' and 'F[n]'
            bursts = re.sub(r'CPU', '', bursts)

            # Join bursts into a single string for regex matching
            bursts_str = ''.join(bursts)

            # Match numbers, R[n], F[n], IO{N}
            bursts = re.findall(r'\d+|R\[\d+\]|F\[\d+\]|IO\{\d+\}', bursts_str)
            bursts = list(map(str, bursts))

            # Handle resources only (no 'F[n]' in resources_dict)
            resources = re.findall(r'R\[\d+\]', bursts_str)
            for res in resources:
                res_id = res[2:-1]  # Extracting the number inside R[n]
                resources_dict[f"R[{res_id}]"] = True  # Initially, all resources are available

            processes.insert(0,(pid, arrival, priority, bursts))
            BackUp_processes.append(copy.deepcopy((pid, arrival, priority, bursts)))

    # Sort processes by arrival time
    processes.sort(key=lambda x: x[1])
    BackUp_processes.sort(key=lambda x: x[1])
    # Start scheduling processes
    while processes or readyQueue or waitQueue:
        while processes and processes[0][1] <= counter:
            readyQueue.append(processes.pop(0))

        # Sort readyQueue by priority (x[2]) and then by arrival time (x[1])
        readyQueue.sort(key=lambda x: x[1])

        # Print current time and queue states
        print(f"\nTime: {counter}")
        print(f"Ready Queue: {[f'P{p[0]}' for p in readyQueue]}")
        print(f"Waiting Queue: {[f'P{p[0]}' for p in waitQueue]}")

        # Check if there is a process to execute
        if readyQueue:
            current_process = readyQueue.pop(0)
            pid, arrival, priority, cpu_bursts = current_process
            Flag = 0
#***********************************************************************************************************************
#***************************************************** Round Robin *****************************************************
#***********************************************************************************************************************
            if len(readyQueue) > 0 and readyQueue[0][2] == priority:
                readyQueue.append(current_process)
                counter = round_robin(quantum, readyQueue, waitQueue,
                            ganttChartData, counter,resources_dict,allocation,burst_process_sum)
                Flag = 1
#***********************************************************************************************************************
#*************************************************** Finish Round Robin ************************************************
#***********************************************************************************************************************

#***********************************************************************************************************************
#*************************************************** Non-PreemptivePriority ********************************************
#***********************************************************************************************************************

            # Check if cpu_bursts is empty
            if not cpu_bursts:  # Equivalent to checking if cpu_bursts == []
                print(f"Process P{pid} has no CPU bursts left. Removing from the ready queue.")

            # Handle resource acquisition (R[n]) and release (F[n])
            while cpu_bursts and not Flag :
                burst = cpu_bursts.pop(0)  # Remove the burst from the sequence

                # If a resource (R[n]) is found, mark it as False (in use)
                if re.match(r'R\[\d+\]', str(burst)):
                    resource_id = burst[2:-1]  # Extract the number inside R[n]

                    # Check if the resource is available
                    if resources_dict[f"R[{resource_id}]"]:
                        resources_dict[f"R[{resource_id}]"] = False  # Resource is now in use
                        allocation['R' + '[' + str(resource_id) + ']'] = 'P' + str(pid)
                    else:
                        # If the resource is not available, move the process to the waiting queue
                        Save = burst
                        cpu_bursts.insert(0, Save)
                        waitQueue.append((pid, arrival, priority, cpu_bursts, counter))
                        break
                    continue

                # Handle resource release (F[n])
                if re.match(r'F\[\d+\]', str(burst)):
                    force_id = burst[2:-1]  # Extract the number inside F[n]
                    resources_dict[f"R[{force_id}]"] = True  # Mark the resource as available
                    del allocation['R' + '[' + str(force_id) + ']']
                    continue  # Skip to the next burst

                # Handle IO burst (IO{N})
                if re.match(r'IO\{\d+\}', str(burst)):
                    Save = burst
                    # cpu_bursts.append(Save)
                    cpu_bursts.insert(0, Save)
                    io_time = int(burst[3:-1])  # Extract the number inside IO{N}
                    waitQueue.append((pid, arrival, priority, cpu_bursts, counter + io_time))
                    break

                # Handle numerical burst time
                try:
                    burst_time = int(burst)
                    ganttChartData.append((counter, f"P{pid}", counter + burst_time))
                    counter += burst_time
                    burst_process_sum.append(("P"+str(pid),burst_time))
                except ValueError:
                    pass  # Ignore non-numeric bursts like R[n] or F[n]

        elif not readyQueue or waitQueue:
            # If no process is ready, move time to the next event (if available)
            next_event_time = counter + 1  # Default increment
            if processes and (not waitQueue or processes[0][1] <= counter):
                next_event_time = processes[0][1]
                ganttChartData.append((counter, "---", next_event_time))
                counter = next_event_time
            elif waitQueue:
                next_event_time = min(io[4] for io in waitQueue)  # Next IO completion time
                ganttChartData.append((counter, "---", next_event_time))
                counter = next_event_time
#***********************************************************************************************************************
#***********************************************************************************************************************

#***********************************************************************************************************************
#******************************************************* Waiting Queue *************************************************
#***********************************************************************************************************************
        # Move processes from waitingQueue to readyQueue if their IO is complete or resources become available
        new_waitQueue = []
        for process in waitQueue or new_waitQueue:
            if process[3][0] is None:
                waitQueue.remove(process)
                continue
            # Check for IO burst and its completion
            if process and re.match(r'IO\{\d+\}', process[3][0]):
                pid, arrival, priority, cpu_bursts, last_checked_time = process
                io_burst = cpu_bursts[0]  # Peek at the IO burst (do not remove it yet)
                io_time = int(io_burst[3:-1])  # Extract IO time from IO{N}
                if counter >= last_checked_time:
                    # IO is completed, now remove the IO burst and move to readyQueue
                    cpu_bursts.pop(0)  # Remove the completed IO burst here
                    readyQueue.append((pid, arrival, priority, cpu_bursts))

                else:
                    # IO is not yet completed, keep in waitQueue
                    new_waitQueue.append((pid, arrival, priority, cpu_bursts, last_checked_time))
            else:
                # If the process is waiting for a resource (R[n])
                if process and re.match(r'R\[\d+\]', process[3][0]):
                    pid, arrival, priority, cpu_bursts , time_check = process
                    resource_id = cpu_bursts[0]  # Extract resource ID from R[n]
                    if resources_dict.get(str(resource_id)):  # Assuming resource_id is a variable
                        readyQueue.append((pid, arrival, priority, cpu_bursts))
                    else:
                        time_check = counter
                        # Resource not available, keep in waitQueue
                        new_waitQueue.append((pid, arrival, priority, cpu_bursts, time_check))
                else:
                    # If the process has no more bursts, it’s done
                    pid, arrival, priority, cpu_bursts, last_checked_time = process
                    readyQueue.append((pid, arrival, priority, cpu_bursts))

        # Update waitQueue with processes still waiting
        waitQueue = new_waitQueue
#***********************************************************************************************************************
#***************************************** Check deadlock , and recover if deadlock ************************************
#***********************************************************************************************************************
        if waitQueue:
            # Find processes where the first burst matches R[n]
            processes_with_Rn = [process for process in waitQueue if process[3] and
            re.match(r'R\[\d+\]', process[3][0])]
            # Check if there are at least two such processes
            if len(processes_with_Rn) >= 2:
                for process in processes_with_Rn:
                # Call detect_and_recover_deadlock for all detected processes
                    allocation, resources_dict, waitQueue, readyQueue , BackUp_processes , processes = detect_and_recover_deadlock(
                        allocation, resources_dict, waitQueue, readyQueue,BackUp_processes,processes,counter)
#***********************************************************************************************************************
#************************************* Finished Check deadlock , and recover if deadlock *******************************
#***********************************************************************************************************************

#***********************************************************************************************************************
#********************************************** Final Gantt Chart ******************************************************
#***********************************************************************************************************************
    print("\n\n\033[1mNon-preemptive Priority Scheduling:\033[0m")
    print("\nGantt Chart:")
    print("=" * 37)
    print("|| Start Time ||  Process || End Time    ||")
    print("=" * 37)
    for start, process, end in ganttChartData:
        print(f"|| {start:<12} || {process:<8} || {end:<12} ||")
    print("=" * 37)
#***********************************************************************************************************************
#**************************************************** merged Gantt Chart ***********************************************
#***********************************************************************************************************************
    merged = []

    # Initialize the first tuple
    current_start, current_process, current_end = ganttChartData[0]

    for start, process, end in ganttChartData[1:]:
        if start == current_end and process == current_process:
            # Extend the current interval
            current_end = end
        else:
            # Finalize the current interval and start a new one
            merged.append((current_start, current_process, current_end))
            current_start, current_process, current_end = start, process, end

    # Append the last interval
    merged.append((current_start, current_process, current_end))
#***********************************************************************************************************************
# *************************************** Finished  merged Gantt Chart *************************************************
#***********************************************************************************************************************

#***********************************************************************************************************************
#****************** Calculate Average waiting time, and average turnaround time for all processes **********************
#***********************************************************************************************************************
    waiting_times = []
    Final_turnaround_times = []
    summed_data = defaultdict(int)
    for key, value in burst_process_sum:
        summed_data[key] += value
    summed_Burst = [(key, value) for key, value in summed_data.items()]
    # Track first and last appearance of each process in the Gantt chart
    first_appearance = {}
    last_appearance = {}

    # After merging, calculate waiting and turnaround times for each process
    for start, process, end in merged:
        # Skip "---" (idle) process
        if process == "---":
            continue

        # Initialize first appearance for the process if not already done
        if process not in first_appearance:
            first_appearance[process] = start

        # Update the last appearance for the process
        last_appearance[process] = end

    # Calculate waiting time and turnaround time for each process
    for process in first_appearance:
        last_time = last_appearance[process]
        turnaround_times = {}

        # Turnaround Time
        for i in range(len(Arrival_Time_list)):
            if process == Arrival_Time_list[i][0]:
                first_time = Arrival_Time_list[i][1]
        turnaround_time = last_time - first_time
        turnaround_times[process] = turnaround_time

        Final_turnaround_times.append((process,turnaround_time))

    # ft = Final_turnaround , sb = summed_Burst
    for ft_id, ft_value in Final_turnaround_times:
        for sb_id, sb_value in summed_Burst:
            if ft_id == sb_id:
                for i in BackUp_processes:
                    if f"P{i[0]}" == ft_id and any('IO' in str(element) for element in i):
                        # Extract the number inside 'IO{n}' from the element that matches the pattern
                        for element in i:
                            # Convert element to string before attempting regex
                            element_str = str(element)

                            # Check if the element contains 'IO' and then use regex
                            if 'IO' in element_str:
                                match = re.search(r'IO\{(\d+)\}', element_str)
                                if match:
                                    io_number = match.group(1)  # Extracted number
                                    ft_value -= int(io_number)
                                    break
                waiting_times.append((ft_id, ft_value - sb_value))
                break
#***********************************************************************************************************************
#******************* Finished Average waiting time, and average turnaround time for all processes **********************
#***********************************************************************************************************************

    return merged ,waiting_times ,Final_turnaround_times
#***********************************************************************************************************************
#***************************************************** Main function ***************************************************
#***********************************************************************************************************************
file_path = 'input.txt'
BackUp_processes = []
gantt_chart_data ,waiting_times,Final_turnaround_times = nonPreemptivePriority(file_path,BackUp_processes)
print("\n\n\033[1mNon-preemptive Priority Scheduling:\033[0m")
print("=" * 70)
i = None
#***********************************************************************************************************************
#************************************** Print the Final Gantt Chart after Merged ***************************************
#***********************************************************************************************************************
for start, process, end in gantt_chart_data:
    if i is None:
        print(f"| {start} | {process} | {end} |", end=" ")
    else:
        print(f"{process} | {end} |",end=" ")
    i = end
print("\n",end="")
print("=" * 70)
print("Deadlocked Between : ",deadlock , sep=" ")
print("Deadlocked at:",Deadlock_at)
print("We Terminate : ",Terminate,sep=" ")
print("=" * 70)
#***********************************************************************************************************************
#*************** Print the Average waiting time, and average turnaround time for all processes *************************
#***********************************************************************************************************************
total_waiting_time = sum(waiting_time for process, waiting_time in waiting_times)
total_turnaround_time = sum(turnaround_time for process, turnaround_time in Final_turnaround_times)

avg_waiting_time = total_waiting_time / len(waiting_times)
avg_turnaround_time = total_turnaround_time / len(Final_turnaround_times)

print(f"{'Process':<10}|| {'Waiting Time':<15}|| {'Turnaround Time':<15}")
print("=" * 45)
for i in range(len(Final_turnaround_times)):
    process = Final_turnaround_times[i][0]
    turnaround_time = Final_turnaround_times[i][1]
    waiting_time = waiting_times[i][1]
    print(f"{process:<10}|| {waiting_time:<15}|| {turnaround_time:<15}")

print("=" * 45)
print(f"{'Averages':<10}|| {avg_waiting_time:<15.2f}|| {avg_turnaround_time:<15.2f}")
print("=" * 45)
print("\033[1mThank You \033[0m")
#***********************************************************************************************************************
#***********************************************************************************************************************