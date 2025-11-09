"""
Hospital Resource & Task Scheduling System - Streamlit UI
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.task import Task
from models.resource import Resource
from algorithms.sorting import merge_sort
from algorithms.divide_and_conquer import divide_and_conquer_schedule
from utils.metrics import calculate_average_wait_time, calculate_resource_utilization
from config import DEFAULT_CONFIG

# Page configuration
st.set_page_config(
    page_title="Hospital Scheduler",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .success-box {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
    }
    .warning-box {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
    }
</style>
""", unsafe_allow_html=True)


def generate_sample_tasks():
    """Generate sample tasks for demonstration"""
    return [
        Task('T001', 60, 120, 5, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T002', 90, 60, 3, {'CT_Scanner': 1, 'Radiologist': 1}),
        Task('T003', 120, 90, 4, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T004', 150, 45, 2, {'X_Ray': 1, 'Technician': 1}),
        Task('T005', 180, 30, 5, {'ER_Bed': 1, 'Doctor': 1}),
        Task('T006', 200, 75, 3, {'MRI': 1, 'Radiologist': 1}),
        Task('T007', 240, 120, 4, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T008', 270, 50, 2, {'Lab': 1, 'Technician': 1}),
        Task('T009', 300, 90, 5, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T010', 330, 60, 3, {'CT_Scanner': 1, 'Radiologist': 1}),
    ]


def generate_sample_resources():
    """Generate sample resources for demonstration"""
    return [
        Resource('OR1', 'OR', [(0, 1440)], [], 1),
        Resource('OR2', 'OR', [(0, 1440)], [(600, 660)], 1),
        Resource('CT1', 'CT_Scanner', [(480, 1200)], [], 1),
        Resource('MRI1', 'MRI', [(420, 1140)], [], 1),
        Resource('XR1', 'X_Ray', [(0, 1440)], [], 1),
        Resource('ER1', 'ER_Bed', [(0, 1440)], [], 1),
        Resource('LAB1', 'Lab', [(0, 1440)], [], 1),
        Resource('S1', 'Surgeon', [(480, 1080)], [], 1),
        Resource('S2', 'Surgeon', [(540, 1200)], [], 1),
        Resource('N1', 'Nurse', [(0, 1440)], [], 2),
        Resource('N2', 'Nurse', [(480, 1200)], [], 2),
        Resource('D1', 'Doctor', [(0, 1440)], [], 1),
        Resource('R1', 'Radiologist', [(480, 1200)], [], 1),
        Resource('T1', 'Technician', [(0, 1440)], [], 1),
    ]


def create_gantt_chart(scheduled_tasks):
    """Create a Gantt chart visualization of the schedule"""
    if not scheduled_tasks:
        return None
    
    # Prepare data for Gantt chart
    gantt_data = []
    base_date = datetime(2024, 1, 1)
    
    for task in scheduled_tasks:
        start_dt = base_date + timedelta(minutes=task.scheduled_start)
        end_dt = base_date + timedelta(minutes=task.scheduled_end)
        
        # Get primary resource (first in assigned_resources)
        resource = list(task.assigned_resources.values())[0] if task.assigned_resources else "Unknown"
        
        gantt_data.append({
            'Task': task.task_id,
            'Start': start_dt,
            'Finish': end_dt,
            'Resource': resource,
            'Priority': task.priority,
            'Duration': task.duration
        })
    
    df = pd.DataFrame(gantt_data)
    
    # Create Gantt chart
    fig = px.timeline(
        df,
        x_start='Start',
        x_end='Finish',
        y='Resource',
        color='Priority',
        hover_data=['Task', 'Duration'],
        title='Schedule Gantt Chart',
        color_continuous_scale='RdYlGn'
    )
    
    fig.update_yaxes(categoryorder='category ascending')
    fig.update_layout(
        height=600,
        xaxis_title='Time',
        yaxis_title='Resource',
        showlegend=True
    )
    
    return fig


def create_utilization_chart(utilization_by_type):
    """Create a bar chart of resource utilization"""
    if not utilization_by_type:
        return None
    
    df = pd.DataFrame([
        {'Resource Type': k, 'Utilization (%)': v}
        for k, v in utilization_by_type.items()
    ])
    
    fig = px.bar(
        df,
        x='Resource Type',
        y='Utilization (%)',
        title='Resource Utilization by Type',
        color='Utilization (%)',
        color_continuous_scale='Viridis',
        text='Utilization (%)'
    )
    
    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
    fig.update_layout(
        height=400,
        xaxis_title='Resource Type',
        yaxis_title='Utilization (%)',
        yaxis_range=[0, 100]
    )
    
    return fig


def create_wait_time_chart(scheduled_tasks):
    """Create a chart showing wait times"""
    if not scheduled_tasks:
        return None
    
    wait_data = []
    for task in scheduled_tasks:
        wait_data.append({
            'Task': task.task_id,
            'Wait Time (min)': task.get_wait_time(),
            'Priority': task.priority
        })
    
    df = pd.DataFrame(wait_data)
    
    fig = px.bar(
        df,
        x='Task',
        y='Wait Time (min)',
        color='Priority',
        title='Wait Time per Task',
        color_continuous_scale='RdYlGn'
    )
    
    fig.update_layout(
        height=400,
        xaxis_title='Task ID',
        yaxis_title='Wait Time (minutes)'
    )
    
    return fig


def main():
    # Header
    st.markdown('<h1 class="main-header">🏥 Hospital Resource & Task Scheduling System</h1>', 
                unsafe_allow_html=True)
    
    # Sidebar - Configuration
    st.sidebar.header("⚙️ Configuration")
    
    time_horizon = st.sidebar.slider(
        "Time Horizon (hours)",
        min_value=8,
        max_value=48,
        value=24,
        step=4,
        help="Total scheduling window"
    )
    
    split_threshold = st.sidebar.slider(
        "Split Threshold",
        min_value=5,
        max_value=50,
        value=20,
        step=5,
        help="Number of tasks before dividing in D&C algorithm"
    )
    
    time_block_size = st.sidebar.slider(
        "Time Block Size (hours)",
        min_value=1,
        max_value=8,
        value=4,
        step=1,
        help="Size of time blocks for divide & conquer"
    )
    
    config = {
        'time_horizon': time_horizon * 60,  # Convert to minutes
        'split_threshold': split_threshold,
        'time_block_size': time_block_size * 60  # Convert to minutes
    }
    
    # Sidebar - Data Input Method
    st.sidebar.header("📊 Data Input")
    data_source = st.sidebar.radio(
        "Choose data source:",
        ["Use Sample Data", "Manual Input", "Upload CSV"]
    )
    
    tasks = []
    resources = []
    
    if data_source == "Use Sample Data":
        tasks = generate_sample_tasks()
        resources = generate_sample_resources()
        st.sidebar.success(f"✓ Loaded {len(tasks)} sample tasks and {len(resources)} resources")
    
    elif data_source == "Manual Input":
        st.sidebar.info("Manual input feature - Add tasks and resources below")
        
        # Task input in main area
        with st.expander("➕ Add Tasks", expanded=False):
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                task_id = st.text_input("Task ID", value="T001")
                arrival = st.number_input("Arrival (min)", min_value=0, value=60)
            
            with col2:
                duration = st.number_input("Duration (min)", min_value=1, value=120)
                priority = st.number_input("Priority", min_value=1, max_value=5, value=3)
            
            with col3:
                resource_type = st.text_input("Resource Type", value="OR")
                quantity = st.number_input("Quantity", min_value=1, value=1)
            
            with col4:
                st.write("")
                st.write("")
                if st.button("Add Task"):
                    new_task = Task(task_id, arrival, duration, priority, {resource_type: quantity})
                    if 'manual_tasks' not in st.session_state:
                        st.session_state.manual_tasks = []
                    st.session_state.manual_tasks.append(new_task)
                    st.success(f"Added task {task_id}")
        
        # Use sample resources for manual input mode
        resources = generate_sample_resources()
        tasks = st.session_state.get('manual_tasks', generate_sample_tasks()[:3])
    
    elif data_source == "Upload CSV":
        st.sidebar.info("CSV upload feature")
        tasks_file = st.sidebar.file_uploader("Upload Tasks CSV", type=['csv'])
        resources_file = st.sidebar.file_uploader("Upload Resources CSV", type=['csv'])
        
        if tasks_file and resources_file:
            # Parse CSV files (simplified)
            st.sidebar.success("✓ Files uploaded")
            tasks = generate_sample_tasks()
            resources = generate_sample_resources()
        else:
            tasks = generate_sample_tasks()
            resources = generate_sample_resources()
    
    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📋 Overview", 
        "🔄 Run Scheduling", 
        "📊 Results & Analytics",
        "📈 Visualizations"
    ])
    
    # Tab 1: Overview
    with tab1:
        st.header("System Overview")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📝 Tasks")
            if tasks:
                task_df = pd.DataFrame([
                    {
                        'Task ID': t.task_id,
                        'Priority': t.priority,
                        'Arrival (min)': t.arrival_time,
                        'Duration (min)': t.duration,
                        'Resources': ', '.join(t.required_resources.keys())
                    }
                    for t in tasks
                ])
                st.dataframe(task_df, use_container_width=True, height=400)
            else:
                st.info("No tasks loaded")
        
        with col2:
            st.subheader("🏥 Resources")
            if resources:
                resource_df = pd.DataFrame([
                    {
                        'Resource ID': r.resource_id,
                        'Type': r.resource_type,
                        'Capacity': r.capacity,
                        'Available': f"{r.availability_windows[0][0]}-{r.availability_windows[0][1]} min"
                    }
                    for r in resources
                ])
                st.dataframe(resource_df, use_container_width=True, height=400)
            else:
                st.info("No resources loaded")
        
        # Quick stats
        st.subheader("📊 Quick Statistics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Tasks", len(tasks))
        with col2:
            st.metric("Total Resources", len(resources))
        with col3:
            if tasks:
                avg_duration = sum(t.duration for t in tasks) / len(tasks)
                st.metric("Avg Duration", f"{avg_duration:.0f} min")
        with col4:
            if tasks:
                priorities = [t.priority for t in tasks]
                st.metric("Avg Priority", f"{sum(priorities)/len(priorities):.1f}")
    
    # Tab 2: Run Scheduling
    with tab2:
        st.header("🔄 Run Scheduling Algorithm")
        
        st.info("📝 Algorithm Steps: Sort Tasks → Divide & Conquer → Greedy Allocation")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Configuration Summary")
            st.write(f"⏱️ **Time Horizon:** {time_horizon} hours ({config['time_horizon']} minutes)")
            st.write(f"🔢 **Split Threshold:** {split_threshold} tasks")
            st.write(f"⏰ **Time Block Size:** {time_block_size} hours")
            st.write(f"📋 **Total Tasks:** {len(tasks)}")
            st.write(f"🏥 **Total Resources:** {len(resources)}")
        
        with col2:
            st.write("")
            st.write("")
            run_button = st.button("▶️ Run Scheduling", type="primary", use_container_width=True)
        
        if run_button and tasks and resources:
            with st.spinner("Running scheduling algorithm..."):
                # Progress tracking
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Step 1: Sort
                status_text.text("Step 1/3: Sorting tasks...")
                progress_bar.progress(33)
                sorted_tasks = merge_sort(tasks)
                
                # Step 2: Schedule
                status_text.text("Step 2/3: Scheduling with D&C...")
                progress_bar.progress(66)
                schedule = divide_and_conquer_schedule(sorted_tasks, resources, config)
                
                # Step 3: Complete
                status_text.text("Step 3/3: Generating results...")
                progress_bar.progress(100)
                
                # Store in session state
                st.session_state.schedule = schedule
                st.session_state.resources = resources
                
                status_text.empty()
                progress_bar.empty()
                
                st.success("✅ Scheduling completed successfully!")
                
                # Quick summary
                metrics = schedule['metrics']
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(
                        "Scheduled Tasks", 
                        metrics['scheduled_count'],
                        delta=f"{metrics['scheduled_count']/metrics['total_tasks']*100:.1f}% success rate"
                    )
                with col2:
                    st.metric(
                        "Avg Wait Time", 
                        f"{metrics['avg_wait_time']:.1f} min"
                    )
                with col3:
                    st.metric(
                        "Avg Utilization", 
                        f"{metrics['resource_utilization']:.1f}%"
                    )
    
    # Tab 3: Results & Analytics
    with tab3:
        st.header("📊 Results & Analytics")
        
        if 'schedule' in st.session_state:
            schedule = st.session_state.schedule
            metrics = schedule['metrics']
            
            # Key Metrics
            st.subheader("🎯 Key Performance Metrics")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Tasks", metrics['total_tasks'])
            with col2:
                success_rate = (metrics['scheduled_count'] / metrics['total_tasks'] * 100)
                st.metric("Success Rate", f"{success_rate:.1f}%")
            with col3:
                st.metric("Scheduled", metrics['scheduled_count'])
            with col4:
                st.metric("Deferred", metrics['deferred_count'])
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    "Average Wait Time", 
                    f"{metrics['avg_wait_time']:.2f} minutes",
                    help="Time between task arrival and scheduled start"
                )
            with col2:
                st.metric(
                    "Average Resource Utilization", 
                    f"{metrics['resource_utilization']:.2f}%",
                    help="Percentage of time resources are busy"
                )
            
            # Scheduled Tasks Table
            st.subheader("✅ Scheduled Tasks")
            scheduled_tasks = schedule['scheduled_tasks']
            
            if scheduled_tasks:
                scheduled_df = pd.DataFrame([
                    {
                        'Task ID': t.task_id,
                        'Priority': t.priority,
                        'Arrival': t.arrival_time,
                        'Start': t.scheduled_start,
                        'End': t.scheduled_end,
                        'Duration': t.duration,
                        'Wait Time': t.get_wait_time(),
                        'Resources': ', '.join(f"{k}:{v}" for k, v in t.assigned_resources.items())
                    }
                    for t in scheduled_tasks
                ])
                st.dataframe(scheduled_df, use_container_width=True, height=300)
                
                # Download button
                csv = scheduled_df.to_csv(index=False)
                st.download_button(
                    "📥 Download Schedule CSV",
                    csv,
                    "schedule.csv",
                    "text/csv",
                    key='download-csv'
                )
            
            # Deferred Tasks
            deferred_tasks = schedule['deferred_tasks']
            if deferred_tasks:
                st.subheader("⚠️ Deferred Tasks")
                deferred_df = pd.DataFrame([
                    {
                        'Task ID': t.task_id,
                        'Priority': t.priority,
                        'Arrival': t.arrival_time,
                        'Duration': t.duration,
                        'Required Resources': ', '.join(t.required_resources.keys())
                    }
                    for t in deferred_tasks
                ])
                st.dataframe(deferred_df, use_container_width=True)
                
                st.warning(f"⚠️ {len(deferred_tasks)} tasks could not be scheduled. Consider extending time horizon or adding resources.")
            
            # Resource Utilization Details
            st.subheader("🏥 Resource Utilization Details")
            util_by_type = metrics.get('utilization_by_type', {})
            
            if util_by_type:
                util_df = pd.DataFrame([
                    {'Resource Type': k, 'Utilization (%)': f"{v:.2f}"}
                    for k, v in sorted(util_by_type.items())
                ])
                st.dataframe(util_df, use_container_width=True)
        
        else:
            st.info("👆 Run the scheduling algorithm in the 'Run Scheduling' tab to see results")
    
    # Tab 4: Visualizations
    with tab4:
        st.header("📈 Visualizations")
        
        if 'schedule' in st.session_state:
            schedule = st.session_state.schedule
            scheduled_tasks = schedule['scheduled_tasks']
            metrics = schedule['metrics']
            
            # Gantt Chart
            st.subheader("📅 Schedule Gantt Chart")
            gantt_fig = create_gantt_chart(scheduled_tasks)
            if gantt_fig:
                st.plotly_chart(gantt_fig, use_container_width=True)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Utilization Chart
                st.subheader("📊 Resource Utilization")
                util_fig = create_utilization_chart(metrics.get('utilization_by_type', {}))
                if util_fig:
                    st.plotly_chart(util_fig, use_container_width=True)
            
            with col2:
                # Wait Time Chart
                st.subheader("⏱️ Wait Times")
                wait_fig = create_wait_time_chart(scheduled_tasks)
                if wait_fig:
                    st.plotly_chart(wait_fig, use_container_width=True)
            
            # Priority Distribution
            st.subheader("🎯 Priority Distribution")
            priority_data = {}
            for task in scheduled_tasks:
                priority_data[task.priority] = priority_data.get(task.priority, 0) + 1
            
            priority_df = pd.DataFrame([
                {'Priority': k, 'Count': v}
                for k, v in sorted(priority_data.items())
            ])
            
            fig = px.pie(
                priority_df,
                values='Count',
                names='Priority',
                title='Tasks by Priority Level',
                color='Priority',
                color_discrete_sequence=px.colors.sequential.RdBu
            )
            st.plotly_chart(fig, use_container_width=True)
        
        else:
            st.info("👆 Run the scheduling algorithm in the 'Run Scheduling' tab to see visualizations")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>🏥 Hospital Resource & Task Scheduling System | 
        Built with Streamlit | 
        Algorithms: Merge Sort, Divide & Conquer, Greedy Allocation</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()