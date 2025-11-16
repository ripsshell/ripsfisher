// RipsFisher Dashboard JavaScript
const socket = io();

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    updateDashboardMetrics();
    loadRecentActivity();
    startRealTimeUpdates();
});

// Real-time updates
function startRealTimeUpdates() {
    socket.on('ripsfisher_update', function(data) {
        console.log('Real-time update:', data);
        updateDashboardMetrics();
        addActivityEntry(data);
    });

    socket.on('new_capture', function(captureData) {
        showCaptureAlert(captureData);
        updateDashboardMetrics();
    });
}

// Dashboard functions
function updateDashboardMetrics() {
    fetch('/api/dashboard/metrics')
        .then(response => response.json())
        .then(data => {
            document.getElementById('totalCaptures').textContent = data.total_captures.toLocaleString();
            document.getElementById('activeCampaigns').textContent = data.active_campaigns;
            document.getElementById('uniqueTargets').textContent = data.unique_targets.toLocaleString();
            document.getElementById('successRate').textContent = data.success_rate + '%';
            document.getElementById('activeDomains').textContent = data.active_domains;
        })
        .catch(error => console.error('Error fetching metrics:', error));
}

function loadRecentActivity() {
    fetch('/api/activity/recent')
        .then(response => response.json())
        .then(data => {
            const activityList = document.getElementById('recentActivity');
            if (activityList) {
                activityList.innerHTML = '';
                
                data.activities.forEach(activity => {
                    const li = document.createElement('li');
                    li.className = 'activity-item';
                    li.innerHTML = `
                        <strong>${activity.type}</strong> from ${activity.ip_address}
                        <span class="activity-time">${new Date(activity.timestamp).toLocaleString()}</span>
                    `;
                    activityList.appendChild(li);
                });
            }
        });
}

function addActivityEntry(data) {
    const activityList = document.getElementById('recentActivity');
    if (activityList) {
        const li = document.createElement('li');
        li.className = 'activity-item new-activity';
        li.innerHTML = `
            <strong>${data.event_type}</strong> from ${data.ip_address}
            <span class="activity-time">${new Date().toLocaleString()}</span>
        `;
        activityList.insertBefore(li, activityList.firstChild);
        
        // Remove old activities if list gets too long
        if (activityList.children.length > 10) {
            activityList.removeChild(activityList.lastChild);
        }
    }
}

function showCaptureAlert(captureData) {
    // Create toast notification
    const toast = document.createElement('div');
    toast.className = 'capture-toast';
    toast.innerHTML = `
        <div style="background: #27ae60; color: white; padding: 1rem; border-radius: 6px; margin: 0.5rem 0;">
            <strong>New Credentials Captured!</strong>
            <div>IP: ${captureData.ip_address}</div>
            <div>Time: ${new Date().toLocaleTimeString()}</div>
        </div>
    `;
    
    const container = document.getElementById('alertsContainer') || document.body;
    container.appendChild(toast);
    
    // Remove toast after 5 seconds
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// Campaign functions
function quickCampaign(templateName) {
    const campaignName = `Quick_${templateName}_${Date.now()}`;
    
    fetch('/api/campaigns/quick', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            template: templateName,
            name: campaignName
        })
    })
    .then(response => response.json())
    .then(data => {
        alert(`Campaign created successfully!\nCampaign ID: ${data.campaign_id}\nPhishing URL: ${data.phishing_url}`);
        updateDashboardMetrics();
    })
    .catch(error => {
        console.error('Error creating campaign:', error);
        alert('Error creating campaign. Check console for details.');
    });
}

// Export functions
function exportData(format) {
    window.open(`/api/export/${format}`, '_blank');
}

// Utility functions
function formatTimestamp(timestamp) {
    return new Date(timestamp).toLocaleString();
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        alert('Copied to clipboard!');
    });
}
