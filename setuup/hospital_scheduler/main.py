from algorithms.sorting import merge_sort
from algorithms.divide_and_conquer import divide_and_conquer_schedule
from utils.data_loader import load_tasks_from_csv, load_resources_from_csv, export_schedule_to_csv
from utils.metrics import print_schedule_summary, calculate_average_wait_time, calculate_resource_utilization
from config import load_config
import os


def main():
    """
    Main entry point for Hospital Resource & Task Scheduling System
    """
    print("\n" + "="*70)
    print("HOSPITAL RESOURCE & TASK SCHEDULING SYSTEM")
    print("="*70)
    
    # 1. Load configuration
    config = load_config()
    print(f"\n{'CONFIGURATION':^70}")
    print("-"*70)
    print(f"Time Horizon:        {config['time_horizon']} minutes ({config['time_horizon']/60:.1f} hours)")
    print(f"Split Threshold:     {config['split_threshold']} tasks")
    print(f"Time Block Size:     {config['time_block_size']} minutes ({config['time_block_size']/60:.1f} hours)")
    
    # 2. Load tasks and resources
    print(f"\n{'DATA LOADING':^70}")
    print("-"*70)
    tasks = load_tasks_from_csv('data/tasks.csv')
    resources = load_resources_from_csv('data/resources.csv')
    print(f"✓ Loaded {len(tasks)} tasks")
    print(f"✓ Loaded {len(resources)} resources")
    
    # Display task statistics
    if tasks:
        priorities = [t.priority for t in tasks]
        print(f"\nTask Priority Range: {min(priorities)} to {max(priorities)}")
        print(f"Total Required Duration: {sum(t.duration for t in tasks)} minutes")
    
    # Display resource statistics
    if resources:
        resource_types = {}
        for r in resources:
            resource_types[r.resource_type] = resource_types.get(r.resource_type, 0) + 1
        print(f"\nResource Types: {len(resource_types)}")
        for rtype, count in sorted(resource_types.items()):
            print(f"  - {rtype}: {count}")
    
    # 3. Sort tasks using merge sort
    print(f"\n{'SORTING PHASE':^70}")
    print("-"*70)
    print("Applying merge sort (divide & conquer)...")
    sorted_tasks = merge_sort(tasks)
    print(f"✓ Tasks sorted by priority and arrival time")
    
    # Show top priority tasks
    if sorted_tasks:
        print(f"\nTop 5 Priority Tasks:")
        for i, task in enumerate(sorted_tasks[:5], 1):
            print(f"  {i}. {task.task_id} - Priority: {task.priority}, Arrival: {task.arrival_time}min")
    
    # 4. Schedule tasks using divide & conquer
    print(f"\n{'SCHEDULING PHASE':^70}")
    print("-"*70)
    print("Applying divide & conquer scheduling algorithm...")
    print("Using greedy allocation for task-resource assignment...")
    
    schedule = divide_and_conquer_schedule(sorted_tasks, resources, config)
    
    print(f"✓ Scheduling complete!")
    
    # 5. Display results
    print_schedule_summary(schedule, resources)
    
    # 6. Export schedule
    print(f"{'OUTPUT':^70}")
    print("-"*70)
    try:
        os.makedirs('output', exist_ok=True)
        export_schedule_to_csv(schedule, 'output/schedule.csv')
        print("✓ Schedule exported to: output/schedule.csv")
    except Exception as e:
        print(f"✗ Could not export schedule: {e}")
    
    # 7. Detailed analysis
    scheduled_tasks = schedule['scheduled_tasks']
    deferred_tasks = schedule['deferred_tasks']
    
    if scheduled_tasks:
        print(f"\n{'DETAILED ANALYSIS':^70}")
        print("-"*70)
        
        # Wait time analysis
        wait_times = [t.get_wait_time() for t in scheduled_tasks]
        if wait_times:
            print(f"Wait Time Statistics:")
            print(f"  Minimum:  {min(wait_times):.0f} minutes")
            print(f"  Maximum:  {max(wait_times):.0f} minutes")
            print(f"  Average:  {sum(wait_times)/len(wait_times):.2f} minutes")
            print(f"  Median:   {sorted(wait_times)[len(wait_times)//2]:.0f} minutes")
        
        # Priority distribution of scheduled vs deferred
        scheduled_priorities = [t.priority for t in scheduled_tasks]
        deferred_priorities = [t.priority for t in deferred_tasks] if deferred_tasks else []
        
        print(f"\nPriority Distribution:")
        print(f"  Scheduled - Avg Priority: {sum(scheduled_priorities)/len(scheduled_priorities):.2f}")
        if deferred_priorities:
            print(f"  Deferred  - Avg Priority: {sum(deferred_priorities)/len(deferred_priorities):.2f}")
    
    # 8. Recommendations
    if deferred_tasks:
        print(f"\n{'RECOMMENDATIONS':^70}")
        print("-"*70)
        print(f"⚠ {len(deferred_tasks)} tasks could not be scheduled.")
        print(f"Consider:")
        print(f"  - Extending time horizon beyond {config['time_horizon']} minutes")
        print(f"  - Adding more resources of constrained types")
        print(f"  - Adjusting task priorities or durations")
    
    print("\n" + "="*70)
    print("Scheduling Complete!")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
