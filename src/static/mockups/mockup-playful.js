// The playful gift reveal demo, opened from the share dialog. In a file of its own, not
// inline: the Content-Security-Policy allows no inline scripts.

let currentStep = 0;

const wrappedGift = document.getElementById('wrapped-gift');
const coverReveal = document.getElementById('cover-reveal');
const messageScreen = document.getElementById('message-screen');
const coverImage = document.getElementById('cover-image');
const playBtn = document.getElementById('play-btn');

// Step progression
wrappedGift.addEventListener('click', () => {
    if (currentStep === 0) nextStep();
});

coverImage.addEventListener('click', () => {
    if (currentStep === 1) nextStep();
});

playBtn.addEventListener('click', () => {
    alert('🎵 Starting playback! (This would navigate to the player)');
});

function nextStep() {
    currentStep++;

    switch(currentStep) {
        case 1:
            // Start unwrap animation
            wrappedGift.classList.add('unwrapping');
            createConfetti();
            setTimeout(() => {
                wrappedGift.classList.add('hidden');
                coverReveal.classList.add('active');
            }, 1500);
            break;

        case 2:
            // Show message screen
            coverReveal.classList.remove('active');
            setTimeout(() => {
                messageScreen.classList.add('active');
            }, 300);
            break;

        case 3:
            // Would navigate to player
            alert('🎵 Navigating to player...');
            break;
    }
}

function resetDemo() {
    currentStep = 0;
    wrappedGift.classList.remove('unwrapping', 'hidden');
    coverReveal.classList.remove('active');
    messageScreen.classList.remove('active');
}

function createConfetti() {
    const colors = ['#ffd700', '#ff6b9d', '#667eea', '#764ba2', '#fff'];
    for (let i = 0; i < 50; i++) {
        setTimeout(() => {
            const confetti = document.createElement('div');
            confetti.className = 'confetti';
            confetti.style.left = Math.random() * 100 + '%';
            confetti.style.background = colors[Math.floor(Math.random() * colors.length)];
            confetti.style.animationDelay = Math.random() * 0.5 + 's';
            document.body.appendChild(confetti);
            setTimeout(() => confetti.remove(), 3000);
        }, i * 30);
    }
}

document.getElementById('reset-demo').addEventListener('click', resetDemo);
document.getElementById('next-step').addEventListener('click', nextStep);
