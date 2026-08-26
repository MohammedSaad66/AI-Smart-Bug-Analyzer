// Dynamic API base URL: relative /api for production/Render deployment, with fallback for local dev servers (e.g. port 5500)
const API_BASE_URL = (window.location.port === '5500' || window.location.port === '3000')
    ? 'http://127.0.0.1:8000/api'
    : '/api';

// DOM Element Selectors
const backendStatusDot = document.getElementById('backendStatusDot');
const backendStatusText = document.getElementById('backendStatusText');
const indexStatusDot = document.getElementById('indexStatusDot');
const indexStatusText = document.getElementById('indexStatusText');
const btnInitIndex = document.getElementById('btnInitIndex');

const navAnalyzerTab = document.getElementById('navAnalyzerTab');
const navAnalyticsTab = document.getElementById('navAnalyticsTab');
const analyzerView = document.getElementById('analyzerView');
const analyticsView = document.getElementById('analyticsView');

const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');

const bugTitleInput = document.getElementById('bugTitle');
const bugTextInput = document.getElementById('bugText');
const btnSubmitText = document.getElementById('btnSubmitText');

const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const selectedFileInfo = document.getElementById('selectedFileInfo');
const fileNameDisplay = document.getElementById('fileName');
const btnSubmitFile = document.getElementById('btnSubmitFile');

const emptyState = document.getElementById('emptyState');
const loadingSpinner = document.getElementById('loadingSpinner');
const spinnerText = document.getElementById('spinnerText');
const resultsContainer = document.getElementById('resultsContainer');

const resSubmissionId = document.getElementById('resSubmissionId');
const resOrigLength = document.getElementById('resOrigLength');
const resChunkCount = document.getElementById('resChunkCount');
const resCleanedText = document.getElementById('resCleanedText');
const resChunksList = document.getElementById('resChunksList');
const chunkCountBadge = document.getElementById('chunkCountBadge');
const resSimilarBugsList = document.getElementById('resSimilarBugsList');
const resRawJson = document.getElementById('resRawJson');

// Milestone 4 KB Growth & Analytics Elements
const kbActualFixInput = document.getElementById('kbActualFixInput');
const btnConfirmResolve = document.getElementById('btnConfirmResolve');
const kbSuccessMsg = document.getElementById('kbSuccessMsg');
const resKbStatusBadge = document.getElementById('resKbStatusBadge');

const statTotalSubmissions = document.getElementById('statTotalSubmissions');
const statKbGrowth = document.getElementById('statKbGrowth');
const statResolutionRate = document.getElementById('statResolutionRate');
const statCriticalCount = document.getElementById('statCriticalCount');
const analyticsComponentsList = document.getElementById('analyticsComponentsList');
const analyticsExceptionClusters = document.getElementById('analyticsExceptionClusters');
const analyticsSystemicPatterns = document.getElementById('analyticsSystemicPatterns');

let selectedFile = null;
let currentSubmissionId = null;

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    setInterval(checkHealth, 5000); // Periodic status check every 5 seconds
    setupMainNavNavigation();
    setupTabNavigation();
    setupFileUploadDropzone();
    setupActionListeners();
    fetchPatternAnalytics(); // Initial fetch of pattern analytics
    
    // Set default sample stack trace for easy testing
    if (bugTextInput && !bugTextInput.value) {
        bugTextInput.value = `2026-07-30 10:15:22 ERROR [main] c.a.u.UserAuthService - Authentication failed
java.lang.NullPointerException: Cannot invoke "String.equals(Object)" because "tokenHeader" is null
\tat com.auth.UserAuthService.validateToken(UserAuthService.java:42)
\tat com.api.SecurityFilter.doFilter(SecurityFilter.java:18)
\tat org.apache.catalina.core.ApplicationFilterChain.internalDoFilter(ApplicationFilterChain.java:193)`;
    }
});

// Check API Health & Vector Index Status
async function checkHealth() {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 3000);

    try {
        const response = await fetch(`${API_BASE_URL}/health`, { signal: controller.signal });
        clearTimeout(timeoutId);

        if (!response.ok) throw new Error('Backend HTTP error');
        
        const data = await response.json();
        
        backendStatusDot.className = 'status-dot green';
        backendStatusText.innerText = 'Backend API: Online';
        
        if (data.faiss_index_ready) {
            indexStatusDot.className = 'status-dot green';
            indexStatusText.innerText = 'FAISS Index: Ready';
        } else {
            indexStatusDot.className = 'status-dot yellow';
            indexStatusText.innerText = 'FAISS Index: Initializing';
        }
    } catch (err) {
        clearTimeout(timeoutId);
        backendStatusDot.className = 'status-dot red';
        backendStatusText.innerText = 'Backend API: Offline';
        indexStatusDot.className = 'status-dot red';
        indexStatusText.innerText = 'FAISS Index: Offline';
    }
}

// Milestone 4: Top Main Navigation Switcher
function setupMainNavNavigation() {
    navAnalyzerTab.addEventListener('click', () => {
        navAnalyzerTab.classList.add('active');
        navAnalyticsTab.classList.remove('active');
        analyzerView.classList.remove('hidden');
        analyticsView.classList.add('hidden');
    });

    navAnalyticsTab.addEventListener('click', () => {
        navAnalyticsTab.classList.add('active');
        navAnalyzerTab.classList.remove('active');
        analyticsView.classList.remove('hidden');
        analyzerView.classList.add('hidden');
        fetchPatternAnalytics();
    });
}

// Form Tab Navigation
function setupTabNavigation() {
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetTab = btn.getAttribute('data-tab');
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(targetTab).classList.add('active');
        });
    });
}

// File Drag & Drop logic
function setupFileUploadDropzone() {
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
        }, false);
    });

    dropZone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleSelectedFile(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (fileInput.files.length > 0) {
            handleSelectedFile(fileInput.files[0]);
        }
    });
}

function handleSelectedFile(file) {
    if (!file.name.endsWith('.txt') && !file.name.endsWith('.log')) {
        alert('Invalid file type! Please upload a .txt or .log bug report file.');
        return;
    }
    selectedFile = file;
    fileNameDisplay.innerText = file.name;
    selectedFileInfo.classList.remove('hidden');
}

// Event Action Listeners
function setupActionListeners() {
    // Trigger Kaggle Dataset Indexing
    btnInitIndex.addEventListener('click', async () => {
        btnInitIndex.disabled = true;
        showLoading('Downloading Kaggle dataset & checking FAISS index...');
        try {
            const res = await fetch(`${API_BASE_URL}/dataset/index`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ limit: 500, force_reindex: false })
            });

            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || `Server HTTP ${res.status}`);
            }

            const data = await res.json();
            if (data.status === 'already_indexed') {
                alert(`FAISS Vector Index is ready on disk! Currently hosting ${data.indexed_count} historical bug records.`);
            } else {
                alert(`Index built successfully! Indexed ${data.indexed_count} bug records from ${data.source}.`);
            }
            checkHealth();
        } catch (err) {
            alert(`Dataset Index Error: ${err.message}\n\nPlease verify FastAPI backend server is active at ${API_BASE_URL}.`);
        } finally {
            btnInitIndex.disabled = false;
            hideLoading();
        }
    });



    // Submit Text Bug Report
    btnSubmitText.addEventListener('click', async () => {
        const title = bugTitleInput.value.trim();
        const text = bugTextInput.value.trim();
        
        if (!text) {
            alert('Please enter or paste bug report text first.');
            return;
        }

        showLoading('Preprocessing text, chunking, & querying FAISS RAG...');
        try {
            const res = await fetch(`${API_BASE_URL}/bugs/submit-text`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title, text })
            });
            
            if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
            const data = await res.json();
            renderResults(data);
            fetchPatternAnalytics(); // Update analytics background stats
        } catch (err) {
            alert(`Backend Connection Error: Unable to reach FastAPI backend at ${API_BASE_URL}.\n\nPlease ensure backend server is running.`);
        } finally {
            hideLoading();
        }
    });

    // Submit File Upload
    btnSubmitFile.addEventListener('click', async () => {
        if (!selectedFile) return;

        const formData = new FormData();
        formData.append('file', selectedFile);

        showLoading(`Uploading '${selectedFile.name}' & searching vector store...`);
        try {
            const res = await fetch(`${API_BASE_URL}/bugs/upload-file`, {
                method: 'POST',
                body: formData
            });

            if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
            const data = await res.json();
            renderResults(data);
            fetchPatternAnalytics();
        } catch (err) {
            alert(`Backend Connection Error: Unable to reach FastAPI backend at ${API_BASE_URL}.`);
        } finally {
            hideLoading();
        }
    });

    // Milestone 4: Confirm Resolution & Knowledge Base Growth
    btnConfirmResolve.addEventListener('click', async () => {
        if (!currentSubmissionId) {
            alert('No active submission to resolve.');
            return;
        }

        const actualFixText = kbActualFixInput.value.trim();
        btnConfirmResolve.disabled = true;
        btnConfirmResolve.innerHTML = '<span>Indexing into Vector Store...</span>';

        try {
            const res = await fetch(`${API_BASE_URL}/bugs/${currentSubmissionId}/resolve`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ actual_fix: actualFixText })
            });

            if (!res.ok) throw new Error(`Resolution failed: HTTP ${res.status}`);
            const data = await res.json();

            // Update UI feedback
            kbSuccessMsg.classList.remove('hidden');
            resKbStatusBadge.innerText = 'Status: Resolved (Indexed in KB)';
            resKbStatusBadge.className = 'badge-pill severity-low';
            btnConfirmResolve.innerHTML = '<span>✅ Resolution Confirmed & Indexed</span>';
            
            fetchPatternAnalytics(); // Refresh analytics dashboard
        } catch (err) {
            alert(`Error confirming resolution: ${err.message}`);
            btnConfirmResolve.disabled = false;
            btnConfirmResolve.innerHTML = '<span>✅ Confirm Resolution & Index into Vector Store</span>';
        }
    });
}

// Render Results UI
function renderResults(data) {
    emptyState.classList.add('hidden');
    resultsContainer.classList.remove('hidden');

    currentSubmissionId = data.submission_id;

    // Metrics
    resSubmissionId.innerText = data.submission_id || 'SUB-OK';
    resOrigLength.innerText = `${data.original_length} chars`;
    resChunkCount.innerText = data.chunks ? data.chunks.length : 0;
    chunkCountBadge.innerText = data.chunks ? data.chunks.length : 0;

    // Cleaned Text
    resCleanedText.innerText = data.cleaned_text || '(No cleaned text output)';

    // Reset KB Growth section
    kbSuccessMsg.classList.add('hidden');
    btnConfirmResolve.disabled = false;
    btnConfirmResolve.innerHTML = '<span>✅ Confirm Resolution & Index into Vector Store</span>';
    resKbStatusBadge.innerText = 'Status: Open';
    resKbStatusBadge.className = 'badge-pill kb-status-badge';

    // Pre-fill actual fix input with agent's recommended fix
    if (data.analysis && data.analysis.remediation && data.analysis.remediation.actionable_fix) {
        kbActualFixInput.value = data.analysis.remediation.actionable_fix;
    } else {
        kbActualFixInput.value = '';
    }

    // Chunks List
    resChunksList.innerHTML = '';
    if (data.chunks && data.chunks.length > 0) {
        data.chunks.forEach(c => {
            const chunkEl = document.createElement('div');
            chunkEl.className = 'chunk-item';
            chunkEl.innerHTML = `
                <div class="chunk-header">
                    <span>Chunk #${c.chunk_index}</span>
                    <span>${c.char_length} chars</span>
                </div>
                <code>${escapeHtml(c.content)}</code>
            `;
            resChunksList.appendChild(chunkEl);
        });
    } else {
        resChunksList.innerHTML = '<p class="text-muted">No chunks generated.</p>';
    }

    // Similar Bugs List
    resSimilarBugsList.innerHTML = '';
    if (data.similar_bugs && data.similar_bugs.length > 0) {
        data.similar_bugs.forEach(bug => {
            const bugCard = document.createElement('div');
            bugCard.className = 'bug-card';
            const scorePercent = Math.round(bug.similarity_score * 100);
            const isUserKb = bug.metadata && bug.metadata.source === 'user_resolved_kb';
            
            bugCard.innerHTML = `
                <div class="bug-card-header">
                    <span class="bug-id-tag">${escapeHtml(bug.bug_id)}</span>
                    <span class="score-badge">${isUserKb ? '🌱 User KB Match' : 'Similarity'}: ${scorePercent}%</span>
                </div>
                <div class="bug-title">${escapeHtml(bug.title)}</div>
                <div class="bug-desc">${escapeHtml(bug.description)}</div>
                ${bug.metadata && bug.metadata.resolution ? `<div class="dup-res-summary mt-2"><strong>Confirmed Resolution:</strong> ${escapeHtml(bug.metadata.resolution)}</div>` : ''}
            `;
            resSimilarBugsList.appendChild(bugCard);
        });
    } else {
        resSimilarBugsList.innerHTML = `
            <div class="bug-card">
                <div class="bug-title">No similar historical bugs found.</div>
                <p class="bug-desc">Click "⚡ Index Kaggle Dataset" at the top to build the FAISS vector database!</p>
            </div>
        `;
    }

    // Render Multi-Agent Analysis Pipeline Results
    if (data.analysis) {
        renderAgentAnalysis(data.analysis);
    }

    // Raw JSON Output
    resRawJson.innerText = JSON.stringify(data, null, 2);
}

// Render Multi-Agent Analysis Output
function renderAgentAnalysis(analysis) {
    const agentStatusBadge = document.getElementById('agentStatusBadge');
    const resAgentSeverity = document.getElementById('resAgentSeverity');
    const resAgentPriority = document.getElementById('resAgentPriority');
    const resAgentComponent = document.getElementById('resAgentComponent');
    const resAgentConfidence = document.getElementById('resAgentConfidence');
    const resAgentReasoning = document.getElementById('resAgentReasoning');
    const resLogException = document.getElementById('resLogException');
    const resLogFailurePoint = document.getElementById('resLogFailurePoint');
    const resLogErrorSummary = document.getElementById('resLogErrorSummary');
    const resLogCodePath = document.getElementById('resLogCodePath');

    // Agent Status Badge
    const status = analysis.agent_status || 'fallback_rules';
    if (status === 'completed') {
        agentStatusBadge.className = 'agent-status-badge mode-llm';
        agentStatusBadge.innerText = '🤖 Mode: LLM Agent (Gemini/OpenAI)';
    } else if (status === 'partial_llm') {
        agentStatusBadge.className = 'agent-status-badge mode-partial';
        agentStatusBadge.innerText = '⚡ Mode: Hybrid LLM + Fallback';
    } else {
        agentStatusBadge.className = 'agent-status-badge mode-fallback';
        agentStatusBadge.innerText = '⚙️ Mode: Rule-Based Fallback Engine';
    }

    // Triage Agent Output
    const triage = analysis.triage || {};
    const severity = triage.severity || 'Medium';
    resAgentSeverity.innerText = severity;
    resAgentSeverity.className = `badge-pill severity-${severity.toLowerCase()}`;

    const priority = triage.priority || 'P2';
    resAgentPriority.innerText = priority;
    resAgentPriority.className = `badge-pill priority-${priority.toLowerCase()}`;

    resAgentComponent.innerText = triage.affected_component || 'Core Engine';
    
    const confPercent = triage.confidence_score ? Math.round(triage.confidence_score * 100) : 80;
    resAgentConfidence.innerText = `${confPercent}%`;
    resAgentReasoning.innerText = triage.reasoning || 'Automated classification based on stack trace pattern analysis.';

    // Log Analysis Agent Output
    const logAnalysis = analysis.log_analysis || {};
    resLogException.innerText = logAnalysis.exception_type || 'UnknownException';
    resLogFailurePoint.innerText = logAnalysis.failure_point || 'Unknown Line';
    resLogErrorSummary.innerText = logAnalysis.error_summary || 'No error header detected.';

    // Affected Call Stack Sequence List
    resLogCodePath.innerHTML = '';
    const frames = logAnalysis.affected_code_path || [];
    if (frames.length > 0) {
        frames.forEach((frame, idx) => {
            const li = document.createElement('li');
            li.innerHTML = `<span class="frame-idx">#${idx + 1}</span> <code>${escapeHtml(frame)}</code>`;
            resLogCodePath.appendChild(li);
        });
    } else {
        resLogCodePath.innerHTML = '<li><span class="text-muted">No stack frames identified.</span></li>';
    }

    // Root Cause Analysis Agent Output
    const rootCause = analysis.root_cause || {};
    const resRcConfidenceTag = document.getElementById('resRcConfidenceTag');
    const resRcHypothesis = document.getElementById('resRcHypothesis');
    const resRcEvidenceList = document.getElementById('resRcEvidenceList');

    const rcConfScore = rootCause.confidence_score ? Math.round(rootCause.confidence_score * 100) : 85;
    resRcConfidenceTag.innerText = `Confidence: ${rcConfScore}%`;
    resRcHypothesis.innerText = rootCause.cause_hypothesis || 'Formulating hypothesis based on stack trace dereference pattern...';

    resRcEvidenceList.innerHTML = '';
    const evidenceItems = rootCause.supporting_evidence || [];
    if (evidenceItems.length > 0) {
        evidenceItems.forEach(ev => {
            const li = document.createElement('li');
            li.className = 'evidence-item';
            li.innerHTML = `<span class="ev-id">${escapeHtml(ev.bug_id)}</span> <span><strong>${escapeHtml(ev.title)}:</strong> ${escapeHtml(ev.relevance)}</span>`;
            resRcEvidenceList.appendChild(li);
        });
    } else {
        resRcEvidenceList.innerHTML = '<li><span class="text-muted">No historical evidence linked.</span></li>';
    }

    // Duplicate Detection Agent Output
    const dupResult = analysis.duplicate_detection || {};
    const resDupBadge = document.getElementById('resDupBadge');
    const resDupContainer = document.getElementById('resDupContainer');

    if (dupResult.is_duplicate) {
        resDupBadge.className = 'badge-pill severity-critical';
        resDupBadge.innerText = `⚠️ Duplicate Detected (${dupResult.match_count} Matches)`;
    } else {
        resDupBadge.className = 'badge-pill severity-low';
        resDupBadge.innerText = `✅ Unique Defect Report`;
    }

    resDupContainer.innerHTML = '';
    const matches = dupResult.top_matches || [];
    if (matches.length > 0) {
        matches.forEach(m => {
            const scorePct = Math.round((m.similarity_score || 0) * 100);
            const dupCard = document.createElement('div');
            dupCard.className = 'dup-card';
            dupCard.innerHTML = `
                <div class="dup-header">
                    <span class="bug-id-tag">${escapeHtml(m.bug_id)}</span>
                    <div class="dup-score-bar-container">
                        <div class="dup-progress-bar">
                            <div class="dup-progress-fill" style="width: ${scorePct}%"></div>
                        </div>
                        <span class="score-badge">${scorePct}% Match</span>
                    </div>
                </div>
                <div class="bug-title">${escapeHtml(m.title)}</div>
                <div class="dup-res-summary"><strong>Historical Fix:</strong> ${escapeHtml(m.resolution_summary)}</div>
            `;
            resDupContainer.appendChild(dupCard);
        });
    } else {
        resDupContainer.innerHTML = '<p class="text-muted">No duplicate matches exceeding similarity threshold (>= 75%).</p>';
    }

    // Remediation Agent Output
    const remediation = analysis.remediation || {};
    const resRemediationFix = document.getElementById('resRemediationFix');
    const resRemediationCode = document.getElementById('resRemediationCode');
    const resRemediationTips = document.getElementById('resRemediationTips');

    resRemediationFix.innerText = remediation.actionable_fix || 'Review failure line and implement null checks.';
    resRemediationCode.innerText = remediation.code_example || '// No code snippet generated.';

    resRemediationTips.innerHTML = '';
    const tips = remediation.prevention_tips || [];
    if (tips.length > 0) {
        tips.forEach(tip => {
            const li = document.createElement('li');
            li.innerText = tip;
            resRemediationTips.appendChild(li);
        });
    } else {
        resRemediationTips.innerHTML = '<li><span class="text-muted">Follow clean coding standards and write automated unit tests.</span></li>';
    }
}

// Milestone 4: Fetch and Render Defect Pattern Analytics
async function fetchPatternAnalytics() {
    try {
        const res = await fetch(`${API_BASE_URL}/analytics`);
        if (!res.ok) return;
        const data = await res.json();
        renderAnalyticsView(data);
    } catch (err) {
        console.warn('Failed to fetch pattern analytics:', err);
    }
}

function renderAnalyticsView(data) {
    // Summary Stat Cards
    statTotalSubmissions.innerText = data.total_submissions || 0;
    statKbGrowth.innerText = data.kb_growth_count || 0;
    statResolutionRate.innerText = `${data.resolution_rate_percent || 0}%`;

    const sevDist = data.severity_distribution || {};
    const critCount = (sevDist['Critical'] || 0) + (sevDist['High'] || 0);
    statCriticalCount.innerText = critCount;

    // Render High Frequency Components
    analyticsComponentsList.innerHTML = '';
    const comps = data.affected_components || [];
    if (comps.length > 0) {
        comps.forEach(c => {
            const item = document.createElement('div');
            item.className = 'component-bar-item';
            item.innerHTML = `
                <div class="comp-bar-header">
                    <span>${escapeHtml(c.component)}</span>
                    <span>${c.count} bugs (${c.percentage}%)</span>
                </div>
                <div class="comp-bar-track">
                    <div class="comp-bar-fill" style="width: ${c.percentage}%"></div>
                </div>
            `;
            analyticsComponentsList.appendChild(item);
        });
    } else {
        analyticsComponentsList.innerHTML = '<p class="text-muted">No components logged yet.</p>';
    }

    // Render Exception Clusters
    analyticsExceptionClusters.innerHTML = '';
    const clusters = data.exception_clusters || [];
    if (clusters.length > 0) {
        clusters.forEach(cl => {
            const div = document.createElement('div');
            div.className = 'cluster-item';
            div.innerHTML = `
                <span class="cluster-name">${escapeHtml(cl.exception_type)}</span>
                <span class="cluster-count-tag">${cl.count} occurrences (${cl.percentage}%)</span>
            `;
            analyticsExceptionClusters.appendChild(div);
        });
    } else {
        analyticsExceptionClusters.innerHTML = '<p class="text-muted">No exception clusters calculated.</p>';
    }

    // Render Systemic Root Cause Patterns
    analyticsSystemicPatterns.innerHTML = '';
    const patterns = data.systemic_patterns || [];
    if (patterns.length > 0) {
        patterns.forEach(p => {
            const card = document.createElement('div');
            card.className = 'systemic-pattern-card';
            card.innerHTML = `
                <div class="pattern-theme">${escapeHtml(p.theme)}</div>
                <div class="pattern-area">Subsystem: ${escapeHtml(p.affected_area)} (${p.frequency_count} defects)</div>
                <div class="pattern-desc">${escapeHtml(p.description)}</div>
                <div class="pattern-rec"><strong>💡 Recommendation:</strong> ${escapeHtml(p.recommendation)}</div>
            `;
            analyticsSystemicPatterns.appendChild(card);
        });
    } else {
        analyticsSystemicPatterns.innerHTML = '<p class="text-muted">No systemic patterns identified.</p>';
    }
}

// Helpers
function showLoading(msg) {
    emptyState.classList.add('hidden');
    resultsContainer.classList.add('hidden');
    spinnerText.innerText = msg || 'Processing...';
    loadingSpinner.classList.remove('hidden');
}

function hideLoading() {
    loadingSpinner.classList.add('hidden');
}

function escapeHtml(text) {
    if (!text) return '';
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
