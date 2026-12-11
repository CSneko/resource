import os
import json
import hashlib
import markdown
import shutil
import re
from datetime import datetime
from PIL import Image
import html
from urllib.parse import quote

# =========================
# HTML 模板
# 注意：占位符改为 %%FULL_PATH%% / %%INFO%% / %%CONTENT%%
#       模板内部不再使用 .format()，所有 { } 直接写，无需双写转义
# =========================

template = """
<html>
<head>
<meta charset="utf-8">
<title>%%FULL_PATH%% - CrystalNekoの资源站</title>

<style>
html, body {
    margin: 0;
    padding: 0;
    min-height: 100vh;
    background-size: cover;
    background-position: center;
}

body {
    background: url('https://www.loliapi.com/acg') fixed;
    font-family: Arial, sans-serif;
}

.container {
    max-width: 800px;
    margin: 20px auto;
    background: rgba(255, 255, 255, 0.9);
    border-radius: 15px;
    padding: 30px;
    box-shadow: 0 0 20px rgba(0,0,0,0.2);
}

.entry {
    text-decoration: none !important;
    color: #333 !important;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px;
    margin: 8px 0;
    background: rgba(245, 245, 245, 0.9);
    border-radius: 8px;
    transition: all 0.3s;
    cursor: pointer;
}

.entry:hover {
    transform: translateX(10px);
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    background: rgba(235, 245, 255, 0.9);
}

.file-info {
    display: flex;
    gap: 15px;
    color: #666;
    font-size: 0.9em;
}

h1 {
    color: #333;
}

a {
    color: #2c82c9;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

/* 视图控制条 */
.view-controls {
    display: flex;
    gap: 10px;
    align-items: center;
}
.view-controls select, .view-controls button {
    padding: 4px 8px;
    border-radius: 4px;
    border: 1px solid #ccc;
    background: white;
    cursor: pointer;
}
.view-controls button.active {
    background: #2c82c9;
    color: white;
    border-color: #2c82c9;
}

/* 图标视图 */
.icon-view {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 15px;
}
.icon-view .entry {
    flex-direction: column;
    text-align: center;
    padding: 15px 8px;
    transform: none !important;
}
.icon-view .entry:hover {
    transform: scale(1.03) !important;
}
.icon-view .entry-icon {
    font-size: 3em;
    margin-bottom: 8px;
    width: 100%;
    overflow: hidden;
}
.icon-view .entry-icon img {
    max-width: 100%;
    max-height: 120px;
    object-fit: contain;
    border-radius: 6px;
}
.icon-view .entry-name {
    word-break: break-all;
    font-size: 0.9em;
    margin-bottom: 4px;
}
.icon-view .file-info {
    justify-content: center;
}

/* 模态框通用 */
.modal {
    display: none;
    position: fixed;
    z-index: 1000;
    left: 0;
    top: 0;
    width: 100%;
    height: 100%;
    background-color: rgba(0,0,0,0.5);
}

.modal-content {
    background: rgba(255,255,255,0.95);
    margin: 5% auto;
    padding: 25px;
    border-radius: 12px;
    width: 80%;
    max-width: 800px;
    max-height: 80vh;
    overflow-y: auto;
    box-shadow: 0 5px 30px rgba(0,0,0,0.3);
    position: relative;
}

.btn {
    padding: 8px 20px;
    border: none;
    border-radius: 6px;
    background: #2c82c9;
    color: white;
    cursor: pointer;
    font-size: 14px;
    margin-right: 10px;
}

.btn:hover {
    background: #1a5c8a;
}

.btn-close {
    background: #999;
}

/* 下载模态框进度条 */
.progress-container {
    margin: 15px 0;
}

.progress-bar {
    width: 100%;
    height: 20px;
    background: #eee;
    border-radius: 10px;
    overflow: hidden;
    margin: 8px 0;
}

.progress-fill {
    height: 100%;
    width: 0%;
    background: linear-gradient(90deg, #4CAF50, #8BC34A);
    transition: width 0.2s;
}

.sub-progress {
    height: 10px;
    margin: 2px 0;
    background: #f0f0f0;
}

.sub-fill {
    height: 100%;
    width: 0%;
    background: #64B5F6;
}

.download-segments {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(68px, 1fr));
    gap: 4px 8px;
    margin-top: 8px;
}

.download-game {
    margin-top: 16px;
}

.download-game summary {
    cursor: pointer;
}

.download-game canvas {
    display: block;
    width: 100%;
    max-width: 480px;
    margin: 8px 0;
    border: 1px solid #dcd4ef;
    border-radius: 8px;
    cursor: pointer;
}

/* 文本预览 */
.text-preview {
    white-space: pre-wrap;
    font-family: monospace;
    background: #f8f8f8;
    padding: 15px;
    border-radius: 8px;
    max-height: 50vh;
    overflow: auto;
    margin-bottom: 50px;
}

.text-download-btn {
    position: absolute;
    bottom: 20px;
    right: 25px;
}
</style>
</head>

<body>

<div class="container">

<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
<h1>📁 %%FULL_PATH%%</h1>
<div style="display:flex; gap:15px; align-items:center;">
  <div class="view-controls">
    <select id="sortSelect">
      <option value="name-asc">名称 ↑</option>
      <option value="name-desc">名称 ↓</option>
      <option value="size-asc">大小 ↑</option>
      <option value="size-desc">大小 ↓</option>
    </select>
    <button id="listViewBtn" class="active">📋 列表</button>
    <button id="iconViewBtn">🎨 图标</button>
  </div>
  <a href="/settings.html">⚙ 设置</a>
</div>
</div>

%%INFO%%

<div style="margin: 20px 0;">
<a href="../">⬆ 上级目录</a>
</div>

<div id="fileContainer">
%%CONTENT%%
</div>

<hr>
<div style="text-align:center;">
<img src="https://c.cneko.org/c/@CrystalNeko?p=res" alt="访问计数" />
</div>

</div>

<!-- 下载模态框 -->
<div id="downloadModal" class="modal">
  <div class="modal-content">
    <h3 id="dlFileName"></h3>
    <p id="dlFileSize"></p>
    <label><input type="checkbox" id="dlMultiThread" checked> 启用多线程下载</label>
    <div id="dlProgressArea" class="progress-container"></div>
    <button id="dlStartBtn" class="btn">开始下载</button>
    <button id="dlCloseBtn" class="btn btn-close">关闭</button>
    <details id="dlGame" class="download-game">
      <summary>小游戏 · 猫猫跳跳</summary>
      <canvas id="dlGameCanvas" width="480" height="144" tabindex="0" aria-label="猫猫跳跳：点击画面或按空格跳过水坑">猫猫跳跳需要支持 Canvas 的浏览器。</canvas>
      <button id="dlGameJump" type="button" class="btn">开始游戏</button>
      <span id="dlGameScore">得分：0</span>
      <p id="dlGameStatus" role="status">点画面或按空格跳过水坑。</p>
    </details>
  </div>
</div>

<!-- 预览模态框（音视频/图片/文本） -->
<div id="previewModal" class="modal">
  <div class="modal-content">
    <h3 id="prevTitle"></h3>
    <div id="prevContent" style="margin:15px 0;"></div>
    <button id="prevCloseBtn" class="btn btn-close" style="position:absolute; top:15px; right:15px;">关闭</button>
  </div>
</div>

<!-- 错误模态框 -->
<div id="errorModal" class="modal">
  <div class="modal-content">
    <h3>⚠ 错误</h3>
    <p id="errorMsg"></p>
    <button id="errorCloseBtn" class="btn btn-close">关闭</button>
  </div>
</div>

<script>
(function(){
    const settings = JSON.parse(localStorage.getItem("siteSettings") || "{}");

    if(settings.bgUrl){
        document.body.style.background = `url('${settings.bgUrl}') fixed`;
        document.body.style.backgroundSize = "cover";
    }
    if(settings.fontColor) document.body.style.color = settings.fontColor;
    if(settings.fontSize) document.body.style.fontSize = settings.fontSize + "px";
    if(settings.linkColor) document.querySelectorAll("a").forEach(a=>a.style.color = settings.linkColor);
    if(settings.folderWidth) document.querySelector(".container").style.maxWidth = settings.folderWidth + "px";
    if(settings.folderHeight) document.querySelectorAll(".entry").forEach(e=>e.style.minHeight = settings.folderHeight + "px");
    if(settings.folderColor) document.querySelectorAll(".entry").forEach(e=>e.style.background = settings.folderColor);
    if(settings.bgColor) document.body.style.backgroundColor = settings.bgColor;
    if(settings.bgOpacity) document.querySelector(".container").style.background = `rgba(255,255,255,${settings.bgOpacity})`;
})();
</script>

<script>
// ============ 工具函数 ============

function formatSize(size) {
    for (const unit of ['B', 'KB', 'MB', 'GB', 'TB']) {
        if (size < 1024.0) return `${size.toFixed(1)} ${unit}`;
        size /= 1024.0;
    }
    return `${size.toFixed(1)} PB`;
}

function formatSpeed(bytesPerSec) {
    if (bytesPerSec < 1024) return bytesPerSec.toFixed(1) + ' B/s';
    if (bytesPerSec < 1024*1024) return (bytesPerSec/1024).toFixed(1) + ' KB/s';
    return (bytesPerSec/(1024*1024)).toFixed(1) + ' MB/s';
}

// ============ 下载与合并 ============

async function downloadWithProgress(url, onProgress) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const contentLength = response.headers.get('Content-Length');
    const total = contentLength ? parseInt(contentLength, 10) : 0;
    const reader = response.body.getReader();
    const chunks = [];
    let received = 0;
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        received += value.length;
        if (onProgress) onProgress(received, total);
    }
    const buf = new Uint8Array(received);
    let pos = 0;
    for (const chunk of chunks) {
        buf.set(chunk, pos);
        pos += chunk.length;
    }
    return buf.buffer;
}

async function downloadAllParts(parts, useMulti, concurrency, progressCallbacks) {
    const results = new Array(parts.length);
    let active = 0;
    let index = 0;
    const dlPart = async (i) => {
        const part = parts[i];
        const onProg = (loaded, total) => {
            if (progressCallbacks.partProgress) progressCallbacks.partProgress(i, loaded, total);
        };
        const data = await downloadWithProgress(part.name, onProg);
        results[i] = data;
        if (progressCallbacks.partComplete) progressCallbacks.partComplete(i);
    };
    return new Promise((resolve, reject) => {
        const next = () => {
            while (active < concurrency && index < parts.length) {
                const i = index++;
                active++;
                dlPart(i).then(() => { active--; next(); }).catch(reject);
            }
            if (active === 0 && index === parts.length) resolve(results);
        };
        next();
    });
}

async function mergePartsToBlob(partsInfo, useMulti, onProgress, onPartProgress, requestedThreads) {
    const totalSize = partsInfo.reduce((s, p) => s + p.size, 0);
    const partTotals = partsInfo.map(p => p.size);
    const partLoaded = new Array(partsInfo.length).fill(0);
    let downloaded = 0;

    const progressCallbacks = {
        partProgress: (i, loaded, total) => {
            const delta = loaded - partLoaded[i];
            if (delta > 0) {
                downloaded += delta;
                partLoaded[i] = loaded;
                if (onProgress) onProgress(downloaded, totalSize);
            }
            if (onPartProgress) onPartProgress(i, loaded, total);
        },
        partComplete: (i) => {
            const remaining = partTotals[i] - partLoaded[i];
            if (remaining > 0) {
                downloaded += remaining;
                partLoaded[i] = partTotals[i];
                if (onProgress) onProgress(downloaded, totalSize);
            }
            if (onPartProgress) onPartProgress(i, partTotals[i], partTotals[i]);
        }
    };

    // 从设置中读取下载线程数
    let concurrency = 1;
    if (useMulti) {
        const settings = JSON.parse(localStorage.getItem("siteSettings") || "{}");
        concurrency = parseInt(settings.downloadThreads, 10) || 6;
    }
    const results = await downloadAllParts(partsInfo, useMulti, concurrency, progressCallbacks);
    const totalLength = results.reduce((sum, buf) => sum + buf.byteLength, 0);
    const merged = new Uint8Array(totalLength);
    let offset = 0;
    for (const buf of results) {
        merged.set(new Uint8Array(buf), offset);
        offset += buf.byteLength;
    }
    return new Blob([merged]);
}

function saveBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 5000);
}

// 直接下载（浏览器默认下载，无模态框）
function downloadFileDirectly(name, url) {
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

// ============ 预览与下载分发 ============

const previewModal = document.getElementById('previewModal');
const prevTitle = document.getElementById('prevTitle');
const prevContent = document.getElementById('prevContent');
const errorModal = document.getElementById('errorModal');
const errorMsg = document.getElementById('errorMsg');

function showError(msg) {
    errorMsg.textContent = msg;
    errorModal.style.display = 'block';
}

const downloadGamePanel = document.getElementById('dlGame');
const resetDownloadGame = initDownloadGame();

function hideDownloadModal(modal) {
    resetDownloadGame();
    downloadGamePanel.open = false;
    modal.style.display = 'none';
}

function initDownloadGame() {
    const canvas = document.getElementById('dlGameCanvas');
    const ctx = canvas.getContext('2d');
    const button = document.getElementById('dlGameJump');
    const status = document.getElementById('dlGameStatus');
    const scoreText = document.getElementById('dlGameScore');
    if (!ctx) {
        button.disabled = true;
        status.textContent = '当前浏览器无法运行小游戏。';
        return () => {};
    }

    const ground = 112;
    const catX = 64;
    const puddleWidth = 32;
    let frame = 0;
    let previousTime;
    let running = false;
    let height = 0;
    let velocity = 0;
    let puddleX = canvas.width - 36;
    let passed = false;
    let score = 0;

    function draw() {
        ctx.fillStyle = '#f5efff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#e5daf7';
        ctx.fillRect(0, ground, canvas.width, canvas.height - ground);
        ctx.fillStyle = '#9b83c9';
        ctx.fillRect(0, ground, canvas.width, 2);
        ctx.fillStyle = '#4886cb';
        ctx.beginPath();
        ctx.ellipse(puddleX + puddleWidth / 2, ground + 1, puddleWidth / 2, 5, 0, 0, Math.PI * 2);
        ctx.fill();

        const catY = ground - height;
        ctx.strokeStyle = '#663b95';
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(catX + 2, catY - 8);
        ctx.quadraticCurveTo(catX - 9, catY - 7, catX - 9, catY - 16);
        ctx.stroke();
        ctx.fillStyle = '#663b95';
        ctx.fillRect(catX, catY - 19, 25, 19);
        ctx.beginPath();
        ctx.moveTo(catX + 1, catY - 17);
        ctx.lineTo(catX + 3, catY - 29);
        ctx.lineTo(catX + 10, catY - 19);
        ctx.lineTo(catX + 17, catY - 19);
        ctx.lineTo(catX + 23, catY - 29);
        ctx.lineTo(catX + 25, catY - 17);
        ctx.fill();
        ctx.fillStyle = '#fff';
        ctx.fillRect(catX + 10, catY - 13, 3, 3);
        ctx.fillRect(catX + 19, catY - 13, 3, 3);
    }

    function stop() {
        running = false;
        cancelAnimationFrame(frame);
        previousTime = undefined;
    }

    function reset() {
        stop();
        height = velocity = score = 0;
        puddleX = canvas.width - 36;
        passed = false;
        button.textContent = '开始游戏';
        scoreText.textContent = '得分：0';
        status.textContent = '点画面或按空格跳过水坑。';
        draw();
    }

    function tick(now) {
        const dt = previousTime === undefined ? 0 : Math.min((now - previousTime) / 1000, 0.033);
        previousTime = now;
        height = Math.max(0, height + velocity * dt);
        velocity = height > 0 ? velocity - 1200 * dt : 0;
        puddleX -= Math.min(310, 165 + score * 9) * dt;

        if (puddleX + puddleWidth > catX + 4 && puddleX < catX + 21 && height < 12) {
            stop();
            button.textContent = '再玩一次';
            status.textContent = '踩到水坑啦！';
        } else if (!passed && puddleX + puddleWidth <= catX + 4) {
            passed = true;
            scoreText.textContent = '得分：' + ++score;
        }
        if (puddleX + puddleWidth < 0) {
            puddleX = canvas.width + Math.random() * 100;
            passed = false;
        }
        draw();
        if (running) frame = requestAnimationFrame(tick);
    }

    function jump() {
        if (!running) {
            reset();
            running = true;
            button.textContent = '跳跃';
            status.textContent = '';
            frame = requestAnimationFrame(tick);
            return;
        }
        if (height === 0) velocity = 330;
    }

    button.addEventListener('click', jump);
    canvas.addEventListener('click', jump);
    downloadGamePanel.addEventListener('keydown', event => {
        if (event.key !== 'ArrowUp' && !(event.target === canvas && event.key === ' ')) return;
        event.preventDefault();
        if (!event.repeat) jump();
    });
    downloadGamePanel.addEventListener('toggle', () => {
        if (!downloadGamePanel.open) reset();
    });
    reset();
    return reset;
}

// 下载窗格（仅用于分片文件）
async function startDownloadFlow(entryEl) {
    const name = entryEl.dataset.name;
    const parts = entryEl.dataset.parts ? JSON.parse(entryEl.dataset.parts) : null;
    const size = parseInt(entryEl.dataset.size);

    const modal = document.getElementById('downloadModal');
    const progressArea = document.getElementById('dlProgressArea');
    const startBtn = document.getElementById('dlStartBtn');
    const closeBtn = document.getElementById('dlCloseBtn');

    document.getElementById('dlFileName').textContent = '📥 下载: ' + name;
    document.getElementById('dlFileSize').textContent = '总大小: ' + formatSize(size) + ' (' + parts.length + ' 个分片)';
    document.getElementById('dlMultiThread').checked = true;
    document.getElementById('dlMultiThread').parentElement.style.display = '';
    progressArea.innerHTML = '';
    startBtn.disabled = false;
    closeBtn.disabled = false;
    closeBtn.textContent = '关闭';

    const newStart = startBtn.cloneNode(true);
    startBtn.parentNode.replaceChild(newStart, startBtn);
    newStart.addEventListener('click', async () => {
        const useMulti = document.getElementById('dlMultiThread').checked;
        newStart.disabled = true;
        closeBtn.disabled = true;

        progressArea.innerHTML = '';
        const mainBar = document.createElement('div');
        mainBar.className = 'progress-bar';
        mainBar.innerHTML = '<div class="progress-fill" id="mainFill" style="width:0%"></div>';
        progressArea.appendChild(mainBar);
        const mainFill = document.getElementById('mainFill');

        const percentSpan = document.createElement('span');
        percentSpan.id = 'dlPercent';
        percentSpan.textContent = '0%';
        percentSpan.style.marginLeft = '10px';
        progressArea.appendChild(percentSpan);

        const speedSpan = document.createElement('span');
        speedSpan.id = 'dlSpeed';
        speedSpan.textContent = '0 B/s';
        speedSpan.style.marginLeft = '10px';
        progressArea.appendChild(speedSpan);

        let subBars = [];
        if (useMulti) {
            const subContainer = document.createElement('div');
            subContainer.className = 'download-segments';
            parts.forEach((p, i) => {
                const bar = document.createElement('div');
                bar.className = 'progress-bar sub-progress';
                bar.innerHTML = `<div class="progress-fill sub-fill" id="subFill${i}" style="width:0%"></div>`;
                subContainer.appendChild(bar);
            });
            progressArea.appendChild(subContainer);
            subBars = parts.map((_, i) => document.getElementById(`subFill${i}`));
        }

        let lastTime = Date.now();
        let lastLoaded = 0;
        let downloaded = 0;
        let sampledBytes = 0;
        let sampledAt = performance.now();
        const updateSlowHint = addSlowDownloadHint(progressArea);
        const slowMonitor = setInterval(() => {
            const now = performance.now();
            updateSlowHint((downloaded - sampledBytes) * 1000 / (now - sampledAt), now);
            sampledBytes = downloaded;
            sampledAt = now;
        }, 1000);
        const maxSpeed = 10 * 1024 * 1024;

        try {
            const blob = await mergePartsToBlob(parts, useMulti,
                (loaded, total) => {
                    downloaded = loaded;
                    const percent = (loaded / total * 100).toFixed(1);
                    mainFill.style.width = percent + '%';
                    percentSpan.textContent = percent + '%';

                    const now = Date.now();
                    const elapsed = (now - lastTime) / 1000;
                    if (elapsed > 0.3) {
                        const speed = (loaded - lastLoaded) / elapsed;
                        speedSpan.textContent = formatSpeed(speed);
                        const ratio = Math.min(speed / maxSpeed, 1);
                        const red = 255;
                        const green = Math.round(255 * (1 - ratio));
                        const blue = Math.round(255 * (1 - ratio));
                        speedSpan.style.color = `rgb(${red},${green},${blue})`;
                        speedSpan.style.fontWeight = speed > maxSpeed ? 'bold' : 'normal';
                        lastTime = now;
                        lastLoaded = loaded;
                    }
                },
                (i, loaded, total) => {
                    if (useMulti && subBars[i]) {
                        subBars[i].style.width = (loaded / total * 100) + '%';
                    }
                }
            );
            if (useMulti) subBars.forEach(b => b.style.width = '100%');
            saveBlob(blob, name);
            hideDownloadModal(modal);
        } catch (err) {
            showError('下载失败: ' + err.message);
        } finally {
            clearInterval(slowMonitor);
            newStart.disabled = false;
            closeBtn.disabled = false;
        }
    });

    closeBtn.onclick = () => hideDownloadModal(modal);
    modal.style.display = 'block';
}

const downloadMiB = 1024 * 1024;
const stallPromptMs = 8000;
const stallTimeoutMs = 30000;
const slowDownloadMs = 10000;
const slowDownloadSpeed = 128 * 1024;
const maxDownloadThreads = 24;
const maxSegmentRetries = 4;
const progressIntervalMs = 100;
const refreshHintAfterMs = 45000;

function addSlowDownloadHint(container) {
    const hint = document.createElement('p');
    hint.hidden = true;
    hint.setAttribute('role', 'status');
    hint.textContent = '如果感觉太慢的话呢，等几分钟后刷新一下可能会快一点哦。刷新页面会重新开始当前下载。';
    container.appendChild(hint);
    let slowSince = null;
    return (speed, now) => {
        slowSince = speed < slowDownloadSpeed ? (slowSince ?? now) : null;
        hint.hidden = slowSince === null || now - slowSince < refreshHintAfterMs;
    };
}

function defaultDownloadThreads(size, configuredThreads) {
    if (size <= downloadMiB) return 1;
    if (size <= 4 * downloadMiB) return 2;
    if (size <= 16 * downloadMiB) return 4;
    if (size <= 25 * downloadMiB) return 6;
    const threads = Number(configuredThreads);
    return Number.isSafeInteger(threads) && threads > 0 ? Math.min(threads, maxDownloadThreads) : 6;
}

function contentRange(response) {
    if (response.status !== 206) return null;
    const match = /^bytes ([0-9]+)-([0-9]+)\/([0-9]+)$/i.exec(response.headers.get('Content-Range') || '');
    if (!match) return null;
    const [, start, end, size] = match.map(Number);
    return Number.isSafeInteger(size) && start <= end && end < size ? { start, end, size } : null;
}

async function probeDownload(url, knownSize, signal) {
    const signalController = new AbortController();
    const timeout = setTimeout(() => signalController.abort(), stallPromptMs);
    const abort = () => signalController.abort();
    signal.addEventListener('abort', abort, { once: true });
    try {
        const response = await fetch(url, {
            headers: { Range: 'bytes=0-0' },
            signal: signalController.signal
        });
        const range = contentRange(response);
        if (range && range.start === 0 && range.end === 0 && !hasContentEncoding(response)) {
            return { size: range.size, ranged: true, etag: response.headers.get('ETag') };
        }
        const size = response.status === 200 ? Number(response.headers.get('Content-Length')) : 0;
        return { size: size || knownSize, ranged: false };
    } catch {
        return { size: knownSize, ranged: false };
    } finally {
        clearTimeout(timeout);
        signalController.abort();
        signal.removeEventListener('abort', abort);
    }
}

function hasContentEncoding(response) {
    const encoding = response.headers.get('Content-Encoding');
    return encoding && encoding.toLowerCase() !== 'identity';
}

class RangeUnavailableError extends Error {}
class DownloadHttpError extends Error {
    constructor(status) {
        super(`HTTP ${status}`);
        this.status = status;
    }
}

async function downloadUrlFile(url, metadata, threads, signal, view) {
    let loaded = 0;
    let total = metadata.size;
    let lastLoaded = 0;
    let lastSample = performance.now();
    let lastProgress = -Infinity;
    let averageSpeed = 0;
    let slowSince = null;
    let offered = false;
    let wholeFileActivity = lastSample;
    let wholeFileController;
    const transfers = [];
    let limit = threads;
    let failure;
    let notify = () => {};
    const { ranged, parts } = metadata;

    // Keep received chunks in file order, even if requests finish out of order.
    function newTransfer(source, start, end) {
        return {
            source, start, end, next: start, chunks: [], controller: null,
            lastActivity: 0, retryAt: 0, retries: 0, timedOut: false
        };
    }

    function updateProgress(force = false) {
        const now = performance.now();
        if (!force && now - lastProgress < progressIntervalMs) return;
        lastProgress = now;
        view.progress(loaded, total, transfers);
    }

    function fetchTransfer(transfer) {
        const controller = new AbortController();
        transfer.controller = controller;
        transfer.lastActivity = performance.now();
        transfer.timedOut = false;
        const { source, next, end } = transfer;
        const wholePart = parts && next === 0 && end === source.size - 1;
        void (async () => {
            try {
                const response = await fetch(source.url, {
                    headers: wholePart ? {} : { Range: `bytes=${next}-${end}` },
                    signal: controller.signal
                });
                if (parts && response.status === 200) {
                    // Some hosts can serve a whole split file but cannot resume it with Range.
                    loaded -= transfer.next - transfer.start;
                    transfer.chunks.length = 0;
                    transfer.next = transfer.start;
                    source.etag = response.headers.get('ETag');
                } else {
                    if (wholePart) throw new DownloadHttpError(response.status);
                    if (response.status === 200 || response.status === 416) throw new RangeUnavailableError();
                    if (response.status !== 206) throw new DownloadHttpError(response.status);
                    const range = contentRange(response);
                    if (!range || range.start !== next || range.end !== end || range.size !== source.size ||
                        hasContentEncoding(response) || source.etag && response.headers.get('ETag') !== source.etag) {
                        throw new RangeUnavailableError();
                    }
                }
                const reader = response.body.getReader();
                while (true) {
                    const { done, value } = await reader.read();
                    controller.signal.throwIfAborted();
                    if (done) break;
                    if (transfer.next + value.length > end + 1) {
                        if (parts) throw new RangeUnavailableError('分片大小已变化，请刷新页面后重试。');
                        throw new RangeUnavailableError();
                    }
                    if (!value.length) continue;
                    transfer.chunks.push(value);
                    transfer.next += value.length;
                    transfer.lastActivity = performance.now();
                    loaded += value.length;
                    updateProgress();
                }
                if (transfer.next !== end + 1) throw new Error('分段下载提前结束。');
            } catch (error) {
                if (!failure && !signal.aborted && (!controller.signal.aborted || transfer.timedOut)) {
                    const transient = !(error instanceof RangeUnavailableError) &&
                        (!(error instanceof DownloadHttpError) || [408, 425, 429].includes(error.status) || error.status >= 500);
                    if (transient && transfer.retries < maxSegmentRetries) {
                        transfer.retryAt = performance.now() + 500 * 2 ** transfer.retries + Math.random() * 250;
                        transfer.retries++;
                    } else {
                        failure = transfer.timedOut ? new Error('分段连接多次超时，请稍后重试。') : error;
                    }
                }
                controller.abort();
            } finally {
                if (transfer.controller === controller) transfer.controller = null;
                notify();
            }
        })();
    }

    function fillConnections() {
        let available = limit - transfers.filter(transfer => transfer.controller).length;
        const now = performance.now();
        for (const transfer of transfers) {
            if (available <= 0) break;
            if (!transfer.controller && transfer.next <= transfer.end && transfer.retryAt <= now) {
                fetchTransfer(transfer);
                available--;
            }
        }
    }

    function increaseThreads() {
        const unfinished = transfers.filter(transfer => transfer.next <= transfer.end);
        limit = Math.min(limit + 4, maxDownloadThreads, unfinished.length);
        fillConnections();
        view.threads(limit);
    }

    const abort = () => {
        wholeFileController?.abort();
        transfers.forEach(transfer => transfer.controller?.abort());
        if (failure || signal.aborted) notify();
    };
    signal.throwIfAborted();
    signal.addEventListener('abort', abort, { once: true });
    const monitor = setInterval(() => {
        const now = performance.now();
        const speed = Math.max(0, loaded - lastLoaded) * 1000 / (now - lastSample);
        averageSpeed = averageSpeed * 0.6 + speed * 0.4;
        view.speed(averageSpeed);
        view.refreshHint(averageSpeed, now);
        slowSince = averageSpeed < slowDownloadSpeed ? (slowSince ?? lastSample) : null;
        lastLoaded = loaded;
        lastSample = now;
        if (ranged || parts) {
            for (const transfer of transfers) {
                if (transfer.controller && !transfer.timedOut && now - transfer.lastActivity >= stallTimeoutMs) {
                    transfer.timedOut = true;
                    transfer.controller.abort();
                }
            }
            view.retries(transfers.filter(transfer => transfer.retries > 0 && transfer.next <= transfer.end).length);
            updateProgress(true);
            notify();
        } else if (now - wholeFileActivity >= stallTimeoutMs) {
            failure = new Error('下载连接超时，请重试。');
            abort();
            return;
        }
        const canIncrease = limit < maxDownloadThreads &&
            transfers.filter(transfer => transfer.next <= transfer.end).length > limit;
        const slowConnection = slowSince !== null && now - slowSince >= slowDownloadMs;
        if (!offered && slowConnection && (canIncrease || !ranged && !parts)) {
            offered = true;
            view.slow(canIncrease ? increaseThreads : null, () => {
                failure = new Error('请重试下载。');
                abort();
            });
        }
    }, 1000);

    try {
        if (ranged || parts) {
            if (parts) {
                for (const part of parts) {
                    if (part.size) transfers.push(newTransfer(part, 0, part.size - 1));
                }
            } else {
                const source = { url, size: total, etag: metadata.etag };
                const partSize = Math.max(downloadMiB, Math.ceil(total / (threads * 3)));
                for (let start = 0; start < total; start += partSize) {
                    transfers.push(newTransfer(source, start, Math.min(total, start + partSize) - 1));
                }
            }
            view.threads(Math.max(1, Math.min(limit, transfers.length)));
            updateProgress(true);
            await new Promise((resolve, reject) => {
                notify = () => {
                    if (failure || signal.aborted) reject(failure || signal.reason);
                    else if (transfers.every(transfer => !transfer.controller && transfer.next > transfer.end)) resolve();
                    else fillConnections();
                };
                notify();
            });
            updateProgress(true);
            return new Blob(transfers.flatMap(transfer => transfer.chunks));
        }

        wholeFileController = new AbortController();
        const response = await fetch(url, { signal: wholeFileController.signal });
        if (response.status !== 200) throw new Error(`HTTP ${response.status}`);
        total = Number(response.headers.get('Content-Length')) || metadata.size || 0;
        wholeFileActivity = performance.now();
        const chunks = [];
        const reader = response.body.getReader();
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            if (!value.length) continue;
            chunks.push(value);
            loaded += value.length;
            wholeFileActivity = performance.now();
            updateProgress();
        }
        updateProgress(true);
        return new Blob(chunks);
    } catch (error) {
        throw failure || error;
    } finally {
        clearInterval(monitor);
        signal.removeEventListener('abort', abort);
        abort();
        view.retries(0);
        view.clearNotice();
    }
}

async function startUrlDownloadFlow(name, url, configuredThreads, knownSize = 0, parts = null) {
    const modal = document.getElementById('downloadModal');
    const progressArea = document.getElementById('dlProgressArea');
    const startBtn = document.getElementById('dlStartBtn');
    const closeBtn = document.getElementById('dlCloseBtn');
    const sizeEl = document.getElementById('dlFileSize');
    const controller = new AbortController();
    const { signal } = controller;

    document.getElementById('dlFileName').textContent = '📥 下载: ' + name;
    sizeEl.textContent = '正在检测下载连接…';
    document.getElementById('dlMultiThread').parentElement.style.display = 'none';
    progressArea.replaceChildren();
    closeBtn.disabled = false;
    closeBtn.textContent = '关闭';
    const newStart = startBtn.cloneNode(true);
    startBtn.replaceWith(newStart);
    newStart.disabled = true;
    closeBtn.onclick = () => {
        controller.abort();
        hideDownloadModal(modal);
    };
    modal.style.display = 'block';

    let metadata = parts ? {
        size: knownSize,
        ranged: true,
        parts: parts.map(part => ({ url: encodeURIComponent(part.name), size: part.size }))
    } : await probeDownload(url, knownSize, signal);
    if (signal.aborted) return;
    const showThreads = (threads) => {
        const size = metadata.size ? formatSize(metadata.size) : '大小未知';
        sizeEl.textContent = `${size} · ${threads} 线程`;
    };
    const defaultThreads = () => metadata.ranged ?
        Math.min(metadata.parts?.length ?? Infinity, defaultDownloadThreads(metadata.size, configuredThreads)) : 1;
    showThreads(defaultThreads());
    newStart.disabled = false;

    newStart.onclick = async () => {
        newStart.disabled = true;
        closeBtn.textContent = '取消下载';
        progressArea.innerHTML = `
            <div class="progress-bar"><div class="progress-fill" style="width:0%"></div></div>
            <span>0%</span> <span>0 B/s</span>
            <div class="download-segments"></div>
            <div role="status"></div>
            <div role="status"></div>`;
        const [mainBar, percent, speed, subContainer, retryStatus, notice] = progressArea.children;
        const mainFill = mainBar.firstElementChild;
        let prompted = false;
        let retryRequested = false;
        const view = {
            threads: showThreads,
            refreshHint: addSlowDownloadHint(progressArea),
            progress(loaded, total, transfers) {
                const ratio = total ? Math.min(loaded / total, 1) * 100 : 0;
                mainFill.style.width = ratio + '%';
                percent.textContent = total ? ratio.toFixed(1) + '%' : formatSize(loaded);
                while (transfers.length > 1 && subContainer.children.length < transfers.length) {
                    const bar = document.createElement('div');
                    bar.className = 'progress-bar sub-progress';
                    bar.innerHTML = '<div class="progress-fill sub-fill"></div>';
                    subContainer.appendChild(bar);
                }
                Array.from(subContainer.children).forEach((bar, index) => {
                    const { start, end, next } = transfers[index];
                    const width = (next - start) / (end - start + 1) * 100 + '%';
                    if (bar.firstElementChild.style.width !== width) bar.firstElementChild.style.width = width;
                });
            },
            speed: (bytesPerSecond) => { speed.textContent = formatSpeed(bytesPerSecond); },
            retries(count) {
                const message = count ? `正在续传或重试 ${count} 个分段…` : '';
                if (retryStatus.textContent !== message) retryStatus.textContent = message;
            },
            clearNotice: () => notice.replaceChildren(),
            slow(increase, retry) {
                if (prompted) return;
                prompted = true;
                const message = document.createElement('p');
                message.textContent = increase ? '下载速度较慢或有分段停滞，是否增加线程继续下载？' :
                    '下载速度较慢或连接停滞，是否重试？';
                const accept = document.createElement('button');
                const keep = document.createElement('button');
                accept.className = keep.className = 'btn';
                accept.textContent = increase ? '增加线程' : '重试';
                keep.textContent = '继续等待';
                accept.onclick = () => {
                    view.clearNotice();
                    if (increase) increase();
                    else {
                        retryRequested = true;
                        retry();
                    }
                };
                keep.onclick = view.clearNotice;
                notice.replaceChildren(message, accept, keep);
            }
        };

        try {
            let blob;
            try {
                blob = await downloadUrlFile(url, metadata, defaultThreads(), signal, view);
            } catch (error) {
                if (!(error instanceof RangeUnavailableError) || signal.aborted || metadata.parts) throw error;
                metadata = { ...metadata, ranged: false };
                subContainer.replaceChildren();
                view.progress(0, metadata.size, []);
                view.speed(0);
                showThreads(1);
                blob = await downloadUrlFile(url, metadata, 1, signal, view);
            }
            if (!signal.aborted) {
                saveBlob(blob, name);
                closeBtn.onclick();
            }
        } catch (error) {
            if (!signal.aborted && !retryRequested) showError('下载失败: ' + error.message);
        } finally {
            newStart.disabled = false;
            closeBtn.textContent = '关闭';
            if (retryRequested && !signal.aborted) newStart.click();
        }
    };
}

// 图片预览
async function previewImage(entryEl) {
    const name = entryEl.dataset.name;
    const url = entryEl.dataset.url;
    const parts = entryEl.dataset.parts ? JSON.parse(entryEl.dataset.parts) : null;
    prevTitle.textContent = '🖼 ' + name;
    prevContent.innerHTML = '<div style="text-align:center">加载中...</div>';
    previewModal.style.display = 'block';

    try {
        let imgSrc;
        if (parts) {
            const blob = await mergePartsToBlob(parts, true);
            imgSrc = URL.createObjectURL(blob);
            const release = () => URL.revokeObjectURL(imgSrc);
            previewModal.addEventListener('close', release, {once: true});
        } else {
            imgSrc = url;
        }
        prevContent.innerHTML = `<img src="${imgSrc}" alt="${name}" style="max-width:100%;max-height:70vh;display:block;margin:0 auto;">`;
    } catch (err) {
        prevContent.innerHTML = `<p style="color:red">加载失败: ${err.message}</p>`;
    }
}

// 文本预览
async function previewText(entryEl) {
    const name = entryEl.dataset.name;
    const url = entryEl.dataset.url;
    const parts = entryEl.dataset.parts ? JSON.parse(entryEl.dataset.parts) : null;
    prevTitle.textContent = '📄 ' + name;
    prevContent.innerHTML = '<div style="text-align:center">加载中...</div>';
    previewModal.style.display = 'block';

    try {
        let text, blob;
        if (parts) {
            blob = await mergePartsToBlob(parts, true);
            text = await blob.text();
        } else {
            const resp = await fetch(url);
            blob = await resp.blob();
            text = await blob.text();
        }
        prevContent.innerHTML = `
            <div class="text-preview">${text.replace(/</g, '&lt;').replace(/>/g, '&gt;')}</div>
            <button id="textDownloadBtn" class="btn text-download-btn">⬇ 下载</button>
        `;
        document.getElementById('textDownloadBtn').onclick = () => {
            saveBlob(blob, name);
        };
    } catch (err) {
        prevContent.innerHTML = `<p style="color:red">加载失败: ${err.message}</p>`;
    }
}

// 音视频预览
async function previewMedia(entryEl) {
    const name = entryEl.dataset.name;
    const url = entryEl.dataset.url;
    const parts = entryEl.dataset.parts ? JSON.parse(entryEl.dataset.parts) : null;
    const type = entryEl.dataset.type;

    prevTitle.textContent = (type === 'video' ? '🎬 ' : '🎵 ') + name;
    prevContent.innerHTML = '<div style="text-align:center">加载中...</div>';
    previewModal.style.display = 'block';

    try {
        let blobUrl;
        if (parts) {
            const blob = await mergePartsToBlob(parts, true);
            blobUrl = URL.createObjectURL(blob);
            const release = () => URL.revokeObjectURL(blobUrl);
            previewModal.addEventListener('close', release, {once: true});
        } else {
            blobUrl = url;
        }

        if (type === 'video') {
            prevContent.innerHTML = `<video controls autoplay style="max-width:100%;max-height:60vh;" src="${blobUrl}"></video>`;
        } else {
            prevContent.innerHTML = `<audio controls autoplay style="width:100%;" src="${blobUrl}"></audio>`;
        }
    } catch (err) {
        prevContent.innerHTML = `<p style="color:red">加载失败: ${err.message}</p>`;
    }
}

// 文件条目点击入口
function handleFileClick(entryEl, fromTarget = false) {
    const type = entryEl.dataset.type;
    const size = parseInt(entryEl.dataset.size);
    const name = entryEl.dataset.name;
    const url = entryEl.dataset.url;
    const parts = entryEl.dataset.parts ? JSON.parse(entryEl.dataset.parts) : null;

    if (type === 'link') {
        const redirect = entryEl.dataset.redirect === 'true';
        const threads = parseInt(entryEl.dataset.threads) || 6;
        if (redirect && !fromTarget) {
            window.open(url, '_blank');
        } else {
            startUrlDownloadFlow(name, url, threads);
        }
        return;
    }

    if (fromTarget) {
        const settings = JSON.parse(localStorage.getItem('siteSettings') || '{}');
        startUrlDownloadFlow(name, encodeURIComponent(name), settings.downloadThreads, size, parts);
    } else if (parts && parts.length > 0) {
        startDownloadFlow(entryEl);
    } else if (type === 'video' || type === 'audio') {
        previewMedia(entryEl);
    } else if (type === 'image') {
        previewImage(entryEl);
    } else if (type === 'text' && size < 1048576) {
        previewText(entryEl);
    } else {
        window.location.href = url;
    }
}

// ============ 排序与视图 ============

const fileContainer = document.getElementById('fileContainer');
let currentSort = 'name-asc';
let currentView = 'list';

function applySort() {
    const entries = [...fileContainer.querySelectorAll('.file-entry')];
    const [key, order] = currentSort.split('-');
    entries.sort((a, b) => {
        let valA, valB;
        if (key === 'name') {
            valA = a.dataset.name.toLowerCase();
            valB = b.dataset.name.toLowerCase();
        } else {
            valA = parseInt(a.dataset.size);
            valB = parseInt(b.dataset.size);
        }
        if (valA < valB) return order === 'asc' ? -1 : 1;
        if (valA > valB) return order === 'asc' ? 1 : -1;
        return 0;
    });
    entries.forEach(e => fileContainer.appendChild(e));
}

function applyView() {
    fileContainer.classList.toggle('icon-view', currentView === 'icon');
    document.getElementById('listViewBtn').classList.toggle('active', currentView === 'list');
    document.getElementById('iconViewBtn').classList.toggle('active', currentView === 'icon');

    if (currentView === 'icon') {
        fileContainer.querySelectorAll('.file-entry').forEach(entry => {
            const iconDiv = entry.querySelector('.entry-icon');
            if (!iconDiv) return;
            const thumb = entry.dataset.thumb;
            if (thumb) {
                if (!iconDiv.querySelector('img[data-thumb]')) {
                    iconDiv.innerHTML = `<img data-thumb src="${thumb}" alt="${entry.dataset.name}" style="max-width:100%;max-height:120px;object-fit:contain;">`;
                }
            }
        });
    }
}

function saveViewSettings() {
    localStorage.setItem('fileViewSettings', JSON.stringify({
        sort: currentSort,
        view: currentView
    }));
}

document.getElementById('sortSelect').addEventListener('change', function() {
    currentSort = this.value;
    applySort();
    saveViewSettings();
});
document.getElementById('listViewBtn').addEventListener('click', () => {
    currentView = 'list';
    applyView();
    saveViewSettings();
});
document.getElementById('iconViewBtn').addEventListener('click', () => {
    currentView = 'icon';
    applyView();
    saveViewSettings();
});

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    const saved = JSON.parse(localStorage.getItem('fileViewSettings') || '{}');
    if (saved.sort) {
        currentSort = saved.sort;
        document.getElementById('sortSelect').value = currentSort;
    }
    if (saved.view) {
        currentView = saved.view;
        applyView();
    }
    applySort();

    fileContainer.addEventListener('click', (e) => {
        const entry = e.target.closest('.file-entry');
        if (entry) handleFileClick(entry);
    });

    document.getElementById('prevCloseBtn').onclick = () => {
        previewModal.style.display = 'none';
        previewModal.dispatchEvent(new Event('close'));
    };
    document.getElementById('errorCloseBtn').onclick = () => errorModal.style.display = 'none';
    window.onclick = (event) => {
        if (event.target == previewModal) {
            previewModal.style.display = 'none';
            previewModal.dispatchEvent(new Event('close'));
        }
        if (event.target == errorModal) errorModal.style.display = 'none';
    };

    const params = new URLSearchParams(window.location.search);
    const target = params.get('target');
    if (target) {
        const found = [...fileContainer.querySelectorAll('.file-entry')].find(e => e.dataset.name === target);
        if (found) {
            handleFileClick(found, true);
        } else {
            showError('文件不存在：' + target);
        }
    }
});
</script>
</body>
</html>
"""

# =========================
# 条目模板（用于生成 HTML 片段）
# 注意：这两段用 .format()，因为里面没有 JS，{} 都是纯占位符
# =========================

dir_template = """
<a href="{dir_name}/index.html" class="entry">
<span>📂 {dir_name}</span>
<span class="file-info"><span>{size}</span></span>
</a>
"""

file_entry_template = """
<div class="entry file-entry" data-name="{name}" data-url="{url}" data-type="{type}" data-size="{size}" data-thumb="{thumb}" {parts_attr}>
  <span class="entry-icon">{icon}</span>
  <span class="entry-name">{name}</span>
  <span class="file-info"><span>{size_text}</span></span>
</div>
"""


# =========================
# 工具函数
# =========================

def get_dir_size(start_path):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(start_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)
    return total_size


def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.1f}{unit}"
        size /= 1024.0
    return f"{size:.1f}PB"


def get_file_icon(name):
    ext = name.lower().split('.')[-1]
    icons = {
        "zip": "📦", "rar": "📦", "7z": "📦",
        "mp4": "🎬", "mkv": "🎬", "webm": "🎬", "avi": "🎬",
        "mp3": "🎵", "flac": "🎵", "wav": "🎵", "ogg": "🎵", "m4a": "🎵",
        "png": "🖼", "jpg": "🖼", "jpeg": "🖼", "gif": "🖼", "bmp": "🖼", "svg": "🖼",
        "pdf": "📕", "txt": "📄", "py": "🐍", "html": "🌐", "css": "🎨", "js": "📜",
        "json": "📊", "xml": "📊", "md": "📝", "log": "📜", "yaml": "📄"
    }
    return icons.get(ext, "📄")


def classify_file(name):
    ext = name.lower().split('.')[-1]
    video_exts = {'mp4', 'mkv', 'webm', 'avi', 'mov', 'flv', 'wmv'}
    audio_exts = {'mp3', 'flac', 'wav', 'ogg', 'm4a', 'aac', 'wma'}
    image_exts = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'svg', 'webp'}
    text_exts = {'txt', 'py', 'js', 'html', 'css', 'json', 'xml', 'md', 'log', 'yaml', 'yml', 'sh', 'bat'}
    if ext in video_exts:
        return 'video'
    if ext in audio_exts:
        return 'audio'
    if ext in image_exts:
        return 'image'
    if ext in text_exts:
        return 'text'
    return 'other'


def generate_thumbnail(file_path, thumb_name="thumb.jpg", size=(200, 200)):
    """生成缩略图并保存到同目录下。返回缩略图文件名，失败返回 None。"""
    try:
        img = Image.open(file_path)
        img.thumbnail(size)
        thumb_dir = os.path.dirname(file_path)
        thumb_path = os.path.join(thumb_dir, thumb_name)
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGBA')
            background = Image.new('RGBA', img.size, (255, 255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background.convert('RGB')
        else:
            img = img.convert('RGB')
        img.save(thumb_path, 'JPEG', quality=85)
        return thumb_name
    except Exception as e:
        print(f"⚠️ 缩略图生成失败 ({file_path}): {e}")
        return None


def parse_link_file(file_path):
    """解析 .link 文件，返回字典"""
    data = {}
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if ':' in line:
                    key, value = line.split(':', 1)
                    data[key.strip()] = value.strip()
    except Exception as e:
        print(f"⚠️ 解析 .link 文件失败 ({file_path}): {e}")
    return data


# =========================
# 复制文件
# =========================

def copy_files(source_dir, output_dir):
    exclude_dir = os.path.basename(output_dir)

    for root, dirs, files in os.walk(source_dir):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != exclude_dir]
        files = [f for f in files if not f.startswith('.')]

        rel_path = os.path.relpath(root, source_dir)
        dest_dir = os.path.join(output_dir, rel_path)
        os.makedirs(dest_dir, exist_ok=True)

        for file in files:
            src = os.path.join(root, file)
            dst = os.path.join(dest_dir, file)
            shutil.copy2(src, dst)


# =========================
# 生成 index.html
# =========================

def generate_index_html(root_dir):
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        files = [f for f in files if not f.startswith('.')]

        rel_path = os.path.relpath(root, root_dir)
        full_path = rel_path if rel_path != '.' else 'Home'

        content = ""

        # --- 分片文件识别 ---
        ignored_meta_files = {'index.html', 'info.json', 'info.md', 'update.json', 'updates.json'}
        part_pattern = re.compile(r'^(.+)\.(\d{3,})$')
        potential_parts = {}
        for fn in files:
            if fn in ignored_meta_files or fn.endswith('.link'):
                continue
            m = part_pattern.match(fn)
            if m:
                base = m.group(1)
                part_num = int(m.group(2))
                potential_parts.setdefault(base, []).append((fn, part_num))

        part_groups = {}
        all_part_files = set()
        for base, parts in potential_parts.items():
            parts.sort(key=lambda x: x[1])
            numbers = [p[1] for p in parts]
            if len(parts) >= 2 and numbers == list(range(1, len(parts) + 1)):
                part_groups[base] = parts
                for fn, _ in parts:
                    all_part_files.add(fn)

        # 生成文件夹条目
        for dir_name in sorted(dirs):
            dir_path = os.path.join(root, dir_name)
            dir_size = format_size(get_dir_size(dir_path))
            content += dir_template.format(
                dir_name=dir_name,
                size=dir_size
            )

        # 生成分片组条目（大文件）
        for base in sorted(part_groups.keys()):
            parts = part_groups[base]
            total_size = sum(os.path.getsize(os.path.join(root, fn)) for fn, _ in parts)
            parts_info = []
            for fn, num in parts:
                fpath = os.path.join(root, fn)
                fsize = os.path.getsize(fpath)
                parts_info.append({"name": fn, "size": fsize})
            parts_json = json.dumps(parts_info, ensure_ascii=False)
            icon = get_file_icon(base)
            ftype = classify_file(base)
            content += file_entry_template.format(
                name=html.escape(base, quote=True),
                url="",
                type=ftype,
                size=total_size,
                size_text=format_size(total_size),
                icon=icon,
                thumb="",
                parts_attr=f'data-parts="{html.escape(parts_json, quote=True)}"'
            )

        # 生成 .link 文件条目
        # ★ 修复：extra_attrs 的闭合括号与 content += ... 全部缩进到 for 循环内
        link_files = [f for f in files if f.endswith('.link')]
        for link_file in sorted(link_files):
            link_path = os.path.join(root, link_file)
            link_data = parse_link_file(link_path)
            url = link_data.get('url', '').strip()
            if not url:
                continue
            redirect = link_data.get('redirect', 'false').lower() == 'true'
            try:
                threads = int(link_data.get('threads', 6))
            except ValueError:
                threads = 6
            link_name = link_file[:-5]
            extra_attrs = (
                f'data-redirect="{str(redirect).lower()}" '
                f'data-threads="{threads}"'
            )
            content += file_entry_template.format(
                name=html.escape(link_name, quote=True),
                url=html.escape(url, quote=True),
                type='link',
                size=0,
                size_text='链接',
                icon='🔗',
                thumb='',
                parts_attr=extra_attrs
            )

        # 生成普通文件条目
        for file_name in sorted(files):
            if file_name in ignored_meta_files:
                continue
            if file_name in all_part_files:
                continue
            if file_name.endswith('.link'):
                continue
            file_path = os.path.join(root, file_name)
            file_size = os.path.getsize(file_path)
            icon = get_file_icon(file_name)
            ftype = classify_file(file_name)

            thumb_url = ""
            if ftype == 'image':
                thumb_filename = file_name + ".thumb.jpg"
                thumb_result = generate_thumbnail(file_path, thumb_filename)
                if thumb_result:
                    thumb_url = thumb_filename
                else:
                    thumb_url = ""

            content += file_entry_template.format(
                name=html.escape(file_name, quote=True),
                url=html.escape(file_name, quote=True),
                type=ftype,
                size=file_size,
                size_text=format_size(file_size),
                icon=icon,
                thumb=thumb_url,
                parts_attr=""
            )

        # 生成 info.json
        info = {"files": [], "dirs": []}
        for file_name in files:
            if file_name not in ignored_meta_files:
                file_path = os.path.join(root, file_name)
                with open(file_path, 'rb') as f:
                    sha256_hash = hashlib.sha256(f.read()).hexdigest()
                info["files"].append({
                    "name": file_name,
                    "sha256": sha256_hash,
                    "size": os.path.getsize(file_path)
                })

        for dir_name in dirs:
            dir_path = os.path.join(root, dir_name)
            info["dirs"].append({
                "name": dir_name,
                "size": get_dir_size(dir_path)
            })

        with open(os.path.join(root, 'info.json'), 'w') as f:
            json.dump(info, f, indent=4)

        # info.md 支持
        info_md_path = os.path.join(root, 'info.md')
        info_placeholder = ""
        if os.path.exists(info_md_path):
            with open(info_md_path, 'r', encoding='utf-8') as f:
                info_html = markdown.markdown(f.read())
                info_placeholder = f"<div>{info_html}</div>"

        # ★ 核心修复：使用 replace 代替 format，避免花括号冲突
        index_content = (
            template
            .replace('%%FULL_PATH%%', full_path)
            .replace('%%INFO%%', info_placeholder)
            .replace('%%CONTENT%%', content)
        )

        with open(os.path.join(root, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(index_content)


# =========================
# 自动生成整合包更新检查接口 (mc/modpacks/<Pack>/update.json)
# =========================

_MODPACK_VERSION_RE = re.compile(
    r'[vV]?(\d+(?:[._+\-]\d+)*(?:[._\-]?(?:pre|alpha|beta|rc|snapshot)\d*)?)',
    re.IGNORECASE,
)
_PRERELEASE_RE = re.compile(r'(pre|alpha|beta|rc|snapshot)', re.IGNORECASE)


def extract_modpack_version(filename):
    """从整合包文件名中提取版本号（兼容 1.8.2_0.2.1、1.4.8+0.0.19、1123、1.7.4_0.1.15Pre 等）。"""
    stem = filename
    if stem.lower().endswith('.link'):
        stem = stem[:-5]
    for ext in ('.mrpack', '.zip'):
        if stem.lower().endswith(ext):
            stem = stem[:-len(ext)]
            break
    m = _MODPACK_VERSION_RE.search(stem)
    if not m:
        return ""
    return m.group(1).strip('._+-')


def version_sort_key(version_str):
    """生成用于排序的版本键：数字元组 + 正式版优先于预发布版。"""
    nums = tuple(int(n) for n in re.findall(r'\d+', version_str))
    is_release = 0 if _PRERELEASE_RE.search(version_str) else 1
    return (nums, is_release, version_str.lower())


def is_semver_like(version_str):
    """区分多段版本号（如 1.8.2_0.2.1）与纯数字日期号（如 0721 / 1123）。"""
    return bool(re.search(r'[._+\-]', version_str))


def read_first_changelog_line(pack_dir):
    """若目录内有 changelog.txt 或 info.md，提取简短更新说明作为默认 changelog。"""
    changelog_txt = os.path.join(pack_dir, 'changelog.txt')
    if os.path.isfile(changelog_txt):
        try:
            with open(changelog_txt, 'r', encoding='utf-8') as f:
                text = f.read().strip()
                if text:
                    return text[:160]
        except Exception:
            pass
    info_md = os.path.join(pack_dir, 'info.md')
    if os.path.isfile(info_md):
        try:
            with open(info_md, 'r', encoding='utf-8') as f:
                for raw in f:
                    line = re.sub(r'^[#>*\-\s]+', '', raw).strip()
                    if line:
                        return line[:160]
        except Exception:
            pass
    return ""


def generate_modpack_updates(output_dir):
    """扫描 output/mc/modpacks/*，为每个整合包生成 NekoNeko 更新检查器可直接读取的 update.json。"""
    modpacks_root = os.path.join(output_dir, 'mc', 'modpacks')
    if not os.path.isdir(modpacks_root):
        return

    all_packs = {}
    for pack_name in sorted(os.listdir(modpacks_root)):
        pack_dir = os.path.join(modpacks_root, pack_name)
        if not os.path.isdir(pack_dir) or pack_name.startswith('.'):
            continue

        candidates = []
        for fn in sorted(os.listdir(pack_dir)):
            if fn.startswith('.'):
                continue
            fpath = os.path.join(pack_dir, fn)
            if not os.path.isfile(fpath):
                continue

            lower = fn.lower()
            entry_type = None
            display_name = fn
            direct_url = fn

            if lower.endswith('.mrpack.link') or lower.endswith('.zip.link'):
                link_data = parse_link_file(fpath)
                link_url = link_data.get('url', '').strip()
                if not link_url:
                    continue
                entry_type = 'link'
                display_name = fn[:-5]
                direct_url = link_url
            elif lower.endswith('.mrpack'):
                entry_type = 'file'
                display_name = fn
                direct_url = './' + fn
            elif lower.endswith('.zip'):
                entry_type = 'zip'
                display_name = fn
                direct_url = './' + fn
            else:
                continue

            ver = extract_modpack_version(display_name)
            if not ver:
                continue
            mtime = os.path.getmtime(fpath)
            candidates.append({
                'version': ver,
                'file': display_name,
                'url': direct_url,
                'type': entry_type,
                'mtime': mtime,
                'semver_like': is_semver_like(ver),
            })

        # 若同时存在 .mrpack(.link) 与普通 .zip，优先只把 .mrpack 作为版本列表
        mrpack_candidates = [c for c in candidates if c['file'].lower().endswith('.mrpack')]
        if mrpack_candidates:
            candidates = mrpack_candidates

        if not candidates:
            continue

        # 若目录混用了早期日期号（如 0721）和后续多段版本号（如 1.9.6_0.2.4），
        # 以最新修改文件所属的版本风格为主进行排序，避免 721 > 1 的误判。
        styles = {c['semver_like'] for c in candidates}
        if len(styles) > 1:
            newest_style = max(candidates, key=lambda c: c['mtime'])['semver_like']
            candidates.sort(
                key=lambda c: (c['semver_like'] == newest_style, version_sort_key(c['version']), c['mtime']),
                reverse=True,
            )
        else:
            candidates.sort(
                key=lambda c: (version_sort_key(c['version']), c['mtime']),
                reverse=True,
            )

        latest = candidates[0]
        latest_target_query = f'?target={quote(latest["file"], safe="")}'
        update_data = {
            'pack': pack_name,
            'version': latest['version'],
            'file': latest['file'],
            'downloadUrl': f'./index.html{latest_target_query}',
            'directUrl': latest['url'],
            'changelog': read_first_changelog_line(pack_dir),
            'updatedAt': datetime.fromtimestamp(latest['mtime']).isoformat(timespec='seconds'),
            'versions': [
                {
                    'version': c['version'],
                    'file': c['file'],
                    'downloadUrl': f'./index.html?target={quote(c["file"], safe="")}',
                    'url': c['url'],
                    'type': c['type'],
                }
                for c in candidates
            ],
        }

        # 支持作者在源目录放置手写 update.json 覆盖任意字段（如自定义 changelog / downloadUrl / version）
        update_path = os.path.join(pack_dir, 'update.json')
        if os.path.isfile(update_path):
            try:
                with open(update_path, 'r', encoding='utf-8') as f:
                    manual = json.load(f)
                if isinstance(manual, dict):
                    has_manual_download_url = 'downloadUrl' in manual
                    update_data.update(manual)
                    if not has_manual_download_url and update_data.get('file'):
                        update_data['downloadUrl'] = f'./index.html?target={quote(update_data["file"], safe="")}'
            except Exception as e:
                print(f"⚠️ 合并手动 update.json 失败 ({update_path}): {e}")

        with open(update_path, 'w', encoding='utf-8') as f:
            json.dump(update_data, f, ensure_ascii=False, indent=2)

        summary_download_url = (
            f'./{pack_name}/index.html?target={quote(update_data["file"], safe="")}'
            if update_data.get('file')
            else f'./{pack_name}/index.html'
        )
        all_packs[pack_name] = {
            'version': update_data['version'],
            'file': update_data['file'],
            'updateUrl': f'./{pack_name}/update.json',
            'downloadUrl': summary_download_url,
            'updatedAt': update_data['updatedAt'],
        }

    summary_path = os.path.join(modpacks_root, 'updates.json')
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump({'packs': all_packs}, f, ensure_ascii=False, indent=2)
    print(f"📦 已生成 {len(all_packs)} 个整合包的 update.json 与汇总 updates.json")


# =========================
# 主程序
# =========================

if __name__ == "__main__":
    source_dir = "."
    output_dir = "output"

    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)

    os.makedirs(output_dir, exist_ok=True)

    copy_files(source_dir, output_dir)

    generate_modpack_updates(output_dir)

    generate_index_html(output_dir)

    print("✅ 生成完成")
