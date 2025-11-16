// Templates Management JavaScript
document.addEventListener('DOMContentLoaded', function() {
    loadTemplates();
    setupTemplateEventListeners();
});

function setupTemplateEventListeners() {
    // New template form
    const templateForm = document.getElementById('templateForm');
    if (templateForm) {
        templateForm.addEventListener('submit', function(e) {
            e.preventDefault();
            saveCustomTemplate();
        });
    }

    // Preview template
    document.getElementById('previewTemplate').addEventListener('click', function() {
        previewTemplate();
    });
}

function loadTemplates() {
    fetch('/api/templates')
        .then(response => response.json())
        .then(data => {
            displayTemplates(data.templates);
        })
        .catch(error => console.error('Error loading templates:', error));
}

function displayTemplates(templates) {
    const container = document.getElementById('templatesContainer');
    if (!container) return;

    const defaultTemplates = templates.filter(t => !t.is_custom);
    const customTemplates = templates.filter(t => t.is_custom);

    let html = '<h3>Default Templates</h3>';
    html += '<div class="templates-grid">';
    html += defaultTemplates.map(template => `
        <div class="template-card">
            <div class="template-header">
                <h4>${template.name}</h4>
                <span class="template-category">${template.category}</span>
            </div>
            <div class="template-actions">
                <button onclick="previewTemplateModal('${template.name}')" class="btn btn-primary">Preview</button>
                <button onclick="testTemplate('${template.name}')" class="btn btn-secondary">Test</button>
                <button onclick="useTemplate('${template.name}')" class="btn btn-success">Use</button>
            </div>
        </div>
    `).join('');
    html += '</div>';

    if (customTemplates.length > 0) {
        html += '<h3>Custom Templates</h3>';
        html += '<div class="templates-grid">';
        html += customTemplates.map(template => `
            <div class="template-card custom">
                <div class="template-header">
                    <h4>${template.name}</h4>
                    <span class="template-category">${template.category}</span>
                </div>
                <div class="template-actions">
                    <button onclick="previewTemplateModal('${template.name}')" class="btn btn-primary">Preview</button>
                    <button onclick="testTemplate('${template.name}')" class="btn btn-secondary">Test</button>
                    <button onclick="useTemplate('${template.name}')" class="btn btn-success">Use</button>
                    <button onclick="deleteTemplate('${template.name}')" class="btn btn-danger">Delete</button>
                </div>
            </div>
        `).join('');
        html += '</div>';
    }

    container.innerHTML = html;
}

function saveCustomTemplate() {
    const formData = new FormData(document.getElementById('templateForm'));
    const templateData = {
        name: formData.get('name'),
        html_content: formData.get('html_content'),
        category: formData.get('category')
    };

    fetch('/api/templates', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(templateData)
    })
    .then(response => response.json())
    .then(data => {
        alert('Custom template saved successfully!');
        document.getElementById('templateForm').reset();
        loadTemplates();
    })
    .catch(error => {
        console.error('Error saving template:', error);
        alert('Error saving template.');
    });
}

function previewTemplate() {
    const htmlContent = document.getElementById('html_content').value;
    const previewWindow = window.open('', '_blank');
    previewWindow.document.write(htmlContent);
    previewWindow.document.close();
}

function previewTemplateModal(templateName) {
    const previewUrl = `/phish/${templateName}`;
    const modal = window.open(previewUrl, 'templatePreview', 'width=800,height=600,scrollbars=yes');
}

function testTemplate(templateName) {
    const testUrl = `/phish/${templateName}`;
    window.open(testUrl, '_blank');
}

function useTemplate(templateName) {
    // Redirect to campaigns page with template pre-selected
    window.location.href = `/campaigns?template=${templateName}`;
}

function deleteTemplate(templateName) {
    if (!confirm(`Are you sure you want to delete the template "${templateName}"?`)) {
        return;
    }

    // Note: You'll need to add a DELETE endpoint for templates
    fetch(`/api/templates/${templateName}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        alert('Template deleted successfully');
        loadTemplates();
    })
    .catch(error => {
        console.error('Error deleting template:', error);
        alert('Error deleting template.');
    });
}

// Template editor functions
function insertFormField(fieldType) {
    const textarea = document.getElementById('html_content');
    const startPos = textarea.selectionStart;
    const endPos = textarea.selectionEnd;
    
    let fieldHtml = '';
    switch(fieldType) {
        case 'username':
            fieldHtml = '<input type="text" name="username" placeholder="Username" required>';
            break;
        case 'password':
            fieldHtml = '<input type="password" name="password" placeholder="Password" required>';
            break;
        case 'email':
            fieldHtml = '<input type="email" name="email" placeholder="Email" required>';
            break;
        case 'submit':
            fieldHtml = '<button type="submit">Login</button>';
            break;
        case 'form':
            fieldHtml = '<form action="/collect" method="post">\n  <!-- Form fields go here -->\n</form>';
            break;
    }
    
    textarea.value = textarea.value.substring(0, startPos) + fieldHtml + textarea.value.substring(endPos);
    textarea.focus();
}

function loadTemplateExample() {
    const exampleHtml = `<!DOCTYPE html>
<html>
<head>
    <title>Login Page</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }
        .login-container { max-width: 400px; margin: 100px auto; background: white; padding: 20px; border-radius: 8px; }
        input { width: 100%; padding: 10px; margin: 8px 0; border: 1px solid #ddd; border-radius: 4px; }
        button { width: 100%; padding: 10px; background: #007bff; color: white; border: none; border-radius: 4px; }
    </style>
</head>
<body>
    <div class="login-container">
        <h2>Please Log In</h2>
        <form action="/collect" method="post">
            <input type="text" name="username" placeholder="Username" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Login</button>
        </form>
    </div>
</body>
</html>`;
    
    document.getElementById('html_content').value = exampleHtml;
}
