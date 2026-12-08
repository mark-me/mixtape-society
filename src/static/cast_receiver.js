// The custom Chromecast receiver. In a file of its own, not inline: the Content-Security-Policy
// allows no inline scripts. The player casts to Google's default receiver; this one is only
// used once it is registered as a Cast app.

const context = cast.framework.CastReceiverContext.getInstance();
const playerManager = context.getPlayerManager();

const albumArt = document.getElementById('album-art');
const trackInfo = document.getElementById('track-info');
const trackTitle = document.getElementById('track-title');
const trackArtist = document.getElementById('track-artist');
const trackAlbum = document.getElementById('track-album');
const progressFill = document.getElementById('progress-fill');
const loading = document.querySelector('.loading');
const queueContainer = document.getElementById('queue-container');
const queueList = document.getElementById('queue-list');

let currentQueue = [];
let currentItemId = null;

// Update UI when media loads
playerManager.setMessageInterceptor(
    cast.framework.messages.MessageType.LOAD,
    loadRequestData => {
        console.log('Load request:', loadRequestData);
        
        // Store queue items
        if (loadRequestData.media && loadRequestData.media.queueData) {
            currentQueue = loadRequestData.media.queueData.items || [];
            renderQueue();
        }
        
        return loadRequestData;
    }
);

// Listen for media status changes
playerManager.addEventListener(
    cast.framework.events.EventType.MEDIA_STATUS,
    (event) => {
        const mediaStatus = event.mediaStatus;
        if (mediaStatus && mediaStatus.media) {
            updateUI(mediaStatus.media);
            
            // Update current item ID
            currentItemId = mediaStatus.currentItemId;
            updateQueueHighlight();
        }
    }
);

// Update progress bar
playerManager.addEventListener(
    cast.framework.events.EventType.TIME_UPDATE,
    (event) => {
        const currentTime = playerManager.getCurrentTimeSec();
        const duration = playerManager.getDurationSec();
        
        if (duration > 0) {
            const progress = (currentTime / duration) * 100;
            progressFill.style.width = progress + '%';
        }
    }
);

// Listen for queue changes
playerManager.addEventListener(
    cast.framework.events.EventType.QUEUE_CHANGE,
    (event) => {
        console.log('Queue changed:', event);
        const mediaStatus = playerManager.getMediaInformation();
        if (mediaStatus && mediaStatus.queueData) {
            currentQueue = mediaStatus.queueData.items || [];
            renderQueue();
            updateQueueHighlight();
        }
    }
);

function element(tag, className, text = '') {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
}

function renderQueue() {
    if (currentQueue.length === 0) return;
    
    queueList.innerHTML = '';
    
    currentQueue.forEach((item, index) => {
        const metadata = item.media.metadata;
        
        const queueItem = document.createElement('div');
        queueItem.className = 'queue-item';
        queueItem.dataset.itemId = item.itemId;
        
        // Built with textContent, not innerHTML: titles and artists come from the files' tags
        const number = element('div', 'queue-number', String(index + 1));
        const info = element('div', 'queue-track-info');
        info.append(
            element('div', 'queue-track-title', metadata.title || 'Unknown'),
            element('div', 'queue-track-artist', metadata.artist || 'Unknown Artist'),
        );
        const indicator = element('div', 'current-indicator', '▶');
        indicator.style.display = 'none';
        queueItem.append(number, info, indicator);
        
        queueList.appendChild(queueItem);
    });
    
    queueContainer.style.display = 'flex';
    updateQueueHighlight();
}

function updateQueueHighlight() {
    if (!currentItemId) return;
    
    const queueItems = queueList.querySelectorAll('.queue-item');
    let currentIndex = -1;
    
    queueItems.forEach((item, index) => {
        const itemId = parseInt(item.dataset.itemId);
        const indicator = item.querySelector('.current-indicator');
        
        item.classList.remove('current', 'past');
        indicator.style.display = 'none';
        
        if (itemId === currentItemId) {
            item.classList.add('current');
            indicator.style.display = 'block';
            currentIndex = index;
            
            // Scroll to current item
            item.scrollIntoView({ behavior: 'smooth', block: 'center' });
        } else if (currentIndex !== -1 && index < currentIndex) {
            item.classList.add('past');
        }
    });
}

function updateUI(media) {
    loading.style.display = 'none';
    
    const metadata = media.metadata;
    
    if (metadata) {
        trackTitle.textContent = metadata.title || 'Unknown Track';
        trackArtist.textContent = metadata.artist || 'Unknown Artist';
        trackAlbum.textContent = metadata.albumName || '';
        
        // Update album art
        if (metadata.images && metadata.images.length > 0) {
            albumArt.src = metadata.images[0].url;
            albumArt.style.display = 'block';
            albumArt.classList.add('fade-in');
        } else {
            albumArt.style.display = 'none';
        }
        
        trackInfo.style.display = 'block';
        trackInfo.classList.add('fade-in');
    }
}

// Configure receiver options
const options = new cast.framework.CastReceiverOptions();

// Increase max inactive time to keep session alive longer
options.maxInactivity = 3600; // 1 hour

// Disable idle timeout
options.disableIdleTimeout = false;

// Start the receiver
context.start(options);

console.log('Mixtape Society Chromecast Receiver Started');
