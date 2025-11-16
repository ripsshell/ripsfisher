// campaigns.js - Campaign Management JavaScript
document.addEventListener('DOMContentLoaded', function() {
    console.log('🎯 Campaigns page loaded');
    
    // Load templates and campaigns
    loadTemplates();
    loadCampaigns();
    
    // Setup form handlers
    setupFormHandlers();
    setupQuickCampaigns();
});

function loadTemplates() {
    console.log('📋 Loading templates...');
    
    fetch('/api/templates')
        .then(response => response.json())
        .then(templates => {
            console.log('✅ Templates loaded:', templates);
            populateTemplateSelect(templates);
        })
        .catch(error => {
            console.error('❌ Error loading templates:', error);
            showNotification('Error loading templates', 'error');
        });
}

function populateTemplateSelect(templates) {
    const templateSelect = document.getElementById('templateSelect');
    templateSelect.innerHTML = '<option value="">Select a template...</option>';
    
    templates.forEach(template => {
        if (template.exists) {
            const option = document.createElement('option');
            option.value = template.name;
            option.textContent = `${template.name} (${template.category})`;
            option.dataset.file = template.html_file;
            templateSelect.appendChild(option);
        }
    });
    
    console.log(`✅ Populated ${templates.filter(t => t.exists).length} available templates`);
}

function loadCampaigns() {
    console.log('📊 Loading campaigns...');
    
    fetch('/api/campaigns')
        .then(response => response.json())
        .then(campaigns => {
            console.log('✅ Campaigns loaded:', campaigns);
            displayCampaigns(campaigns);
        })
        .catch(error => {
            console.error('❌ Error loading campaigns:', error);
            showNotification('Error loading campaigns', 'error');
        });
}

function displayCampaigns(campaigns) {
    const container = document.getElementById('campaignsContainer');
    
    if (campaigns.length === 0) {
        container.innerHTML = `
            <div class="campaign-card">
                <p>No campaigns created yet. Create your first campaign above!</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = campaigns.map(campaign => `
        <div class="campaign-card">
            <div class="campaign-header">
                <h4>${campaign.name}</h4>
                <span class="campaign-status ${campaign.status}">${campaign.status}</span>
            </div>
            <div class="campaign-details">
                <p><strong>Description:</strong> ${campaign.description || 'No description'}</p>
                <p><strong>Template:</strong> ${campaign.template_name}</p>
                <p><strong>Created:</strong> ${new Date(campaign.created_at).toLocaleString()}</p>
                <p><strong>Credentials Captured:</strong> <span class="credential-count">${campaign.credential_count || 0}</span></p>
                <p><strong>Phishing URL:</strong> 
                    <span class="phishing-url" onclick="copyToClipboard('${window.location.origin}/phish/${campaign.template_name}')">
                        ${window.location.origin}/phish/${campaign.template_name}
                    </span>
                </p>
            </div>
            <div class="campaign-actions">
                <button class="btn btn-secondary" onclick="previewTemplate('${campaign.template_name}')">Preview</button>
                <button class="btn btn-info" onclick="viewResults(${campaign.id})">View Results</button>
                <button class="btn btn-warning" onclick="toggleCampaignStatus(${campaign.id}, '${campaign.status}')">
                    ${campaign.status === 'active' ? 'Pause' : 'Activate'}
                </button>
            </div>
        </div>
    `).join('');
}

function setupFormHandlers() {
    const campaignForm = document.getElementById('campaignForm');
    
    campaignForm.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const formData = {
            name: document.getElementById('name').value,
            description: document.getElementById('description').value,
            template_name: document.getElementById('templateSelect').value,
            target_group: document.getElementById('target_group').value,
            custom_domain: document.getElementById('custom_domain').value
        };
        
        console.log('📝 Creating campaign:', formData);
        
        fetch('/api/campaigns', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                showNotification('Campaign created successfully!', 'success');
                campaignForm.reset();
                loadCampaigns();
            } else {
                showNotification('Error creating campaign: ' + result.error, 'error');
            }
        })
        .catch(error => {
            console.error('❌ Error creating campaign:', error);
            showNotification('Error creating campaign', 'error');
        });
    });
}

function setupQuickCampaigns() {
    const quickButtons = document.querySelectorAll('.quick-campaign-btn');
    
    quickButtons.forEach(button => {
        button.addEventListener('click', function() {
            const template = this.dataset.template;
            console.log(`🚀 Creating quick campaign for: ${template}`);
            
            const campaignData = {
                name: `${template.charAt(0).toUpperCase() + template.slice(1)} Phishing Campaign`,
                description: `Quick campaign targeting ${template} users`,
                template: template,
                target_group: 'general'
            };
            
            fetch('/api/campaigns/quick', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(campaignData)
            })
            .then(response => response.json())
            .then(result => {
                if (result.success) {
                    showNotification(`Quick ${template} campaign created!`, 'success');
                    loadCampaigns();
                    
                    // Show the phishing URL
                    const phishingUrl = `${window.location.origin}/phish/${template}`;
                    showNotification(`Phishing URL: ${phishingUrl} (copied to clipboard)`, 'info');
                    copyToClipboard(phishingUrl);
                } else {
                    showNotification('Error creating quick campaign: ' + result.message, 'error');
                }
            })
            .catch(error => {
                console.error('❌ Error creating quick campaign:', error);
                showNotification('Error creating quick campaign', 'error');
            });
        });
    });
}

function previewTemplate(templateName) {
    const previewUrl = `/phish/${templateName}`;
    window.open(previewUrl, '_blank');
    console.log(`👁️ Previewing template: ${templateName}`);
}

function viewResults(campaignId) {
    // Redirect to results page filtered by campaign
    window.location.href = `/results?campaign=${campaignId}`;
}

function toggleCampaignStatus(campaignId, currentStatus) {
    const newStatus = currentStatus === 'active' ? 'paused' : 'active';
    
    // You'll need to implement this API endpoint
    console.log(`🔄 Toggling campaign ${campaignId} from ${currentStatus} to ${newStatus}`);
    showNotification(`Campaign status update feature coming soon`, 'info');
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showNotification('URL copied to clipboard!', 'success');
    }).catch(err => {
        console.error('❌ Failed to copy:', err);
        showNotification('Failed to copy URL', 'error');
    });
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        background: ${type === 'success' ? '#d4edda' : type === 'error' ? '#f8d7da' : '#d1ecf1'};
        color: ${type === 'success' ? '#155724' : type === 'error' ? '#721c24' : '#0c5460'};
        border: 1px solid ${type === 'success' ? '#c3e6cb' : type === 'error' ? '#f5c6cb' : '#bee5eb'};
        border-radius: 4px;
        z-index: 1000;
        max-width: 300px;
    `;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 3000);
}
