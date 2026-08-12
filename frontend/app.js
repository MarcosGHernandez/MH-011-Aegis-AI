const WS_URL = 'ws://127.0.0.1:8000/ws/telemetry';
const HTTP_URL = 'http://127.0.0.1:8000';

// DOM Elements
const connStatus = document.getElementById('conn-status');
const videoFeed = document.getElementById('video-feed');
const logContainer = document.getElementById('log-container');
const fpsValue = document.getElementById('fps-value');
const threatLevel = document.getElementById('threat-level');
const alertStatus = document.getElementById('alert-status');
const activeDetections = document.getElementById('active-detections');
const videoSourceForm = document.getElementById('video-source-form');
const videoSourceInput = document.getElementById('video-source-input');

// Login Elements
const loginOverlay = document.getElementById('login-overlay');
const loginForm = document.getElementById('login-form');
const loginError = document.getElementById('login-error');

let authToken = localStorage.getItem('sentinel_token');

loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    
    try {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);
        
        const response = await fetch(`${HTTP_URL}/api/auth/token`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: formData
        });
        
        if (response.ok) {
            const data = await response.json();
            authToken = data.access_token;
            localStorage.setItem('sentinel_token', authToken);
            loginOverlay.style.display = 'none';
            init(); // Start application
        } else {
            loginError.textContent = 'ACCESS DENIED: Invalid credentials.';
        }
    } catch (error) {
        loginError.textContent = 'Connection to Command Center failed.';
    }
});

// Initialization
function init() {
    if (!authToken) return; // Prevent init if not logged in
    loginOverlay.style.display = 'none';
    checkHealth().then(isHealthy => {
        if (isHealthy) {
            initWebSocket();
        }
    });
}

// Start app if already logged in, otherwise wait for login
if (authToken) {
    init();
}

// Globals for Multi-Camera Grid
let activeCameras = {}; // { id: { img, canvas, ctx, badge } }
const videoGrid = document.getElementById('video-grid');
const activeCamsCount = document.getElementById('active-cams-count');
const btnViewGrid = document.getElementById('btn-view-grid');
const btnViewSingle = document.getElementById('btn-view-single');

const valEngine = document.getElementById('val-engine');
const valFps = document.getElementById('val-fps');
const valThreat = document.getElementById('val-threat');
const detectionList = document.getElementById('detection-list');
const bhArms = document.getElementById('bh-arms');
const bhRoi = document.getElementById('bh-roi');
const consoleOutput = document.getElementById('console-output');

// RoI UI Controls
const btnRoiConfig = document.getElementById('btn-roi-config');
const roiEditControls = document.getElementById('roi-edit-controls');
const btnRoiSave = document.getElementById('btn-roi-save');
const btnRoiClear = document.getElementById('btn-roi-clear');
const btnRoiCancel = document.getElementById('btn-roi-cancel');
const videoSection = document.getElementById('video-section');

// View Toggles
btnViewGrid.addEventListener('click', () => {
    videoGrid.classList.remove('single-view');
    btnViewGrid.classList.add('active');
    btnViewSingle.classList.remove('active');
    resizeCanvas();
});

btnViewSingle.addEventListener('click', () => {
    videoGrid.classList.add('single-view');
    btnViewSingle.classList.add('active');
    btnViewGrid.classList.remove('active');
    resizeCanvas();
});

async function loadActiveCameras() {
    try {
        const response = await fetch(`${HTTP_URL}/api/config/cameras`);
        const data = await response.json();
        
        videoGrid.innerHTML = '';
        activeCameras = {};
        activeCamsCount.textContent = data.length;

        data.forEach(cam => {
            const wrapper = document.createElement('div');
            wrapper.className = 'video-wrapper';
            wrapper.id = `wrapper-cam-${cam.id}`;
            
            const img = document.createElement('img');
            img.id = `feed-cam-${cam.id}`;
            img.className = 'video-feed';
            img.style.width = '100%';
            img.style.height = '100%';
            img.style.objectFit = 'fill';
            img.style.position = 'absolute';
            img.style.top = '0';
            img.style.left = '0';
            
            const canvas = document.createElement('canvas');
            canvas.id = `canvas-cam-${cam.id}`;
            canvas.style.position = 'absolute';
            canvas.style.top = '0';
            canvas.style.left = '0';
            canvas.style.zIndex = '2';
            const ctx = canvas.getContext('2d');
            
            const crosshair = document.createElement('div');
            crosshair.className = 'crosshair';
            
            const badge = document.createElement('div');
            badge.className = 'overlay-badge';
            badge.id = `badge-cam-${cam.id}`;
            badge.textContent = `CAM ${cam.id} SECURE`;
            
            wrapper.appendChild(img);
            wrapper.appendChild(canvas);
            wrapper.appendChild(crosshair);
            wrapper.appendChild(badge);
            videoGrid.appendChild(wrapper);
            
            activeCameras[cam.id] = { img, canvas, ctx, badge };
            
            // Start MJPEG stream for this camera
            img.src = `${HTTP_URL}/api/video_feed/${cam.id}?t=${new Date().getTime()}`;
        });
        
        logMessage(`Loaded ${data.length} active cameras from C4 Node.`);
        setTimeout(resizeCanvas, 500);
    } catch (e) {
        logMessage(`Failed to load cameras: ${e}`, 'error');
    }
}

let ws;
let isEditingRoi = false;
let currentPolygon = [];
let savedPolygons = [];

function logMessage(msg, type = 'info') {
    const div = document.createElement('div');
    const time = new Date().toISOString().split('T')[1].slice(0, -1);
    div.textContent = `[${time}] ${msg}`;
    if (type !== 'info') div.className = type;
    consoleOutput.appendChild(div);
    consoleOutput.scrollTop = consoleOutput.scrollHeight;
}

// Check backend health before WebSocket connection
async function checkHealth() {
    try {
        const response = await fetch(`${HTTP_URL}/api/health`);
        const data = await response.json();
        valEngine.textContent = data.detector_engine.includes('TensorRT') ? 'TRT FP16' : 'PT';
        logMessage(`Backend Health: ${data.status} | Engine: ${data.detector_engine}`);
        
        // Load initial RoI configuration
        loadRoiConfig();
        
        return true;
    } catch (e) {
        logMessage('Backend unreachable. Is FastAPI running?', 'error');
        return false;
    }
}

function resizeCanvas() {
    for (const [id, cam] of Object.entries(activeCameras)) {
        const rect = cam.img.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
            cam.canvas.width = rect.width;
            cam.canvas.height = rect.height;
        }
    }
}

window.addEventListener('resize', resizeCanvas);

function initWebSocket() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
        connStatus.classList.add('online');
        logMessage('WebSocket Telemetry Connected.');
        // We load the cameras first, then they set up their own feeds
        loadActiveCameras();
    };

    ws.onclose = () => {
        connStatus.classList.remove('online');
        logMessage('WebSocket Disconnected. Reconnecting in 3s...', 'warning');
        setTimeout(initWebSocket, 3000);
    };

    ws.onerror = (err) => {
        logMessage('WebSocket Error occurred.', 'error');
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'telemetry') {
            handleTelemetry(data);
        }
    };
}

function handleTelemetry(data) {
    // Update Global Metrics
    valFps.textContent = `${data.fps.toFixed(1)} FPS`;
    
    const threatPct = Math.round(data.threat_level * 100);
    valThreat.textContent = `${threatPct}%`;
    valThreat.className = data.is_alert_triggered ? 'value danger' : 'value';

    const cam = activeCameras[data.camera_id];
    if (!cam) return;

    // Update Badge for specific camera
    if (data.is_alert_triggered) {
        cam.badge.className = 'overlay-badge alert';
        cam.badge.textContent = `CAM ${data.camera_id} THREAT DETECTED`;
    } else {
        cam.badge.className = 'overlay-badge';
        cam.badge.textContent = `CAM ${data.camera_id} SECURE`;
    }

    // Update Global Behaviors (could be abstracted per camera later)
    bhArms.className = data.extended_arms_detected ? 'behavior-item active' : 'behavior-item';
    bhRoi.className = data.roi_violation ? 'behavior-item active' : 'behavior-item';

    // Ensure canvas size matches the video element dynamically
    const rect = cam.img.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0 && (cam.canvas.width !== rect.width || cam.canvas.height !== rect.height)) {
        cam.canvas.width = rect.width;
        cam.canvas.height = rect.height;
    }

    // Draw Bounding Boxes on specific Camera Canvas
    cam.ctx.clearRect(0, 0, cam.canvas.width, cam.canvas.height);
    
    // Clear global detection list and show latest from any camera for simplicity
    detectionList.innerHTML = '';

    data.detections.forEach(det => {
        // det.box is [x1, y1, x2, y2] normalized [0..1]
        const x1 = det.box[0] * cam.canvas.width;
        const y1 = det.box[1] * cam.canvas.height;
        const x2 = det.box[2] * cam.canvas.width;
        const y2 = det.box[3] * cam.canvas.height;
        const w = x2 - x1;
        const h = y2 - y1;

        // Draw Box
        cam.ctx.strokeStyle = '#00FF00';
        cam.ctx.lineWidth = 1;
        cam.ctx.strokeRect(x1, y1, w, h);

        // Draw Label Background
        cam.ctx.fillStyle = 'rgba(0, 255, 0, 0.2)';
        cam.ctx.fillRect(x1, y1 - 20, w, 20);

        // Draw Label Text
        cam.ctx.fillStyle = '#00FF00';
        cam.ctx.font = '12px "Courier New", monospace';
        const labelText = `${det.label.toUpperCase()} ${(det.confidence * 100).toFixed(0)}%`;
        cam.ctx.fillText(labelText, x1 + 4, y1 - 6);

        // Add to Sidebar List
        const li = document.createElement('li');
        li.className = 'detection-item';
        li.innerHTML = `<span class="label">CAM ${data.camera_id}: ${det.label.toUpperCase()}</span><span>${(det.confidence * 100).toFixed(1)}%</span>`;
        detectionList.appendChild(li);
    });

    // Draw RoI Polygons for this camera (Assuming RoI is global or we draw on all)
    drawPolygons(cam);
}

function drawPolygons(cam) {
    if (!cam) return;
    // Draw saved polygons
    savedPolygons.forEach(poly => drawSinglePolygon(poly, 'rgba(0, 255, 0, 0.1)', '#00FF00', false, cam));
    
    // Draw polygon currently being edited
    if (isEditingRoi && currentPolygon.length > 0) {
        drawSinglePolygon(currentPolygon, 'rgba(255, 0, 0, 0.2)', '#FF0000', true, cam);
        
        // Draw vertices for current polygon
        currentPolygon.forEach(pt => {
            cam.ctx.fillStyle = '#FF0000';
            cam.ctx.beginPath();
            cam.ctx.arc(pt[0] * cam.canvas.width, pt[1] * cam.canvas.height, 4, 0, Math.PI * 2);
            cam.ctx.fill();
        });
    }
}

function drawSinglePolygon(poly, fillColor, strokeColor, isDrawing = false, cam) {
    if (!cam || poly.length === 0) return;
    
    cam.ctx.beginPath();
    cam.ctx.moveTo(poly[0][0] * cam.canvas.width, poly[0][1] * cam.canvas.height);
    
    for (let i = 1; i < poly.length; i++) {
        cam.ctx.lineTo(poly[i][0] * cam.canvas.width, poly[i][1] * cam.canvas.height);
    }
    
    if (!isDrawing) {
        cam.ctx.closePath();
    }
    
    cam.ctx.fillStyle = fillColor;
    cam.ctx.fill();
    cam.ctx.strokeStyle = strokeColor;
    cam.ctx.lineWidth = 2;
    cam.ctx.stroke();
}

// --- RoI Configuration Logic ---

async function loadRoiConfig() {
    try {
        const response = await fetch(`${HTTP_URL}/api/config/roi`);
        const data = await response.json();
        savedPolygons = data.roi_polygons || [];
        if (savedPolygons.length > 0) {
            logMessage(`Loaded ${savedPolygons.length} Restricted Zones.`);
        }
    } catch (e) {
        logMessage('Failed to load RoI configuration.', 'error');
    }
}

async function saveRoiConfig(polygons) {
    try {
        const response = await fetch(`${HTTP_URL}/api/config/roi`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ roi_polygons: polygons })
        });
        if (response.ok) {
            logMessage('Restricted Zones saved successfully.', 'success');
        }
    } catch (e) {
        logMessage('Failed to save RoI configuration.', 'error');
    }
}

// UI Event Listeners
btnRoiConfig.addEventListener('click', () => {
    isEditingRoi = true;
    currentPolygon = [];
    btnRoiConfig.classList.add('hidden');
    roiEditControls.classList.remove('hidden');
    videoSection.classList.add('editing');
    logMessage('RoI Edit Mode activated. Click on video to draw.');
});

btnRoiCancel.addEventListener('click', () => {
    isEditingRoi = false;
    currentPolygon = [];
    btnRoiConfig.classList.remove('hidden');
    roiEditControls.classList.add('hidden');
    videoSection.classList.remove('editing');
    logMessage('RoI editing cancelled.');
});

btnRoiClear.addEventListener('click', () => {
    savedPolygons = [];
    currentPolygon = [];
    saveRoiConfig(savedPolygons);
    logMessage('All Restricted Zones cleared.');
});

btnRoiSave.addEventListener('click', () => {
    if (currentPolygon.length >= 3) {
        savedPolygons.push([...currentPolygon]);
        saveRoiConfig(savedPolygons);
    } else if (currentPolygon.length > 0) {
        logMessage('Polygon needs at least 3 points.', 'warning');
        return;
    }
    
    isEditingRoi = false;
    currentPolygon = [];
    btnRoiConfig.classList.remove('hidden');
    roiEditControls.classList.add('hidden');
    videoSection.classList.remove('editing');
});

// Canvas Click Event for Drawing (Event Delegation on Video Grid)
videoGrid.addEventListener('click', (e) => {
    if (!isEditingRoi) return;
    
    // Find the canvas that was clicked
    const canvas = e.target.closest('canvas');
    if (!canvas) return;
    
    const rect = canvas.getBoundingClientRect();
    const xClick = e.clientX - rect.left;
    const yClick = e.clientY - rect.top;
    
    // Normalize coordinates [0..1] directly against the canvas size
    const xNorm = xClick / canvas.width;
    const yNorm = yClick / canvas.height;
    
    currentPolygon.push([xNorm, yNorm]);
});

// The boot sequence is now handled via the `init()` function called after login.
