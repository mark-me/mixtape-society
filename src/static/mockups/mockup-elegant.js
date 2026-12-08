// The elegant gift reveal demo, opened from the share dialog. In a file of its own, not
// inline: the Content-Security-Policy allows no inline scripts.

let currentStep = 0;

const initialPrompt = document.getElementById('initial-prompt');
const polaroidContainer = document.getElementById('polaroid-container');
const polaroid = document.getElementById('polaroid');
const linerNotesContainer = document.getElementById('liner-notes-container');
const revealBtn = document.getElementById('reveal-btn');
const playButton = document.getElementById('play-button');

// Step progression
revealBtn.addEventListener('click', () => {
    if (currentStep === 0) nextStep();
});

polaroid.addEventListener('click', () => {
    if (currentStep === 1) {
        // Only allow click after development animation completes (4s)
        setTimeout(() => {
            nextStep();
        }, 100);
    }
});

playButton.addEventListener('click', () => {
    alert('🎵 Starting playback! (This would navigate to the player)');
});

function nextStep() {
    currentStep++;

    switch(currentStep) {
        case 1:
            // Fade out initial prompt
            initialPrompt.classList.add('fade-out');
            setTimeout(() => {
                initialPrompt.classList.add('hidden');
                polaroidContainer.classList.add('active');
            }, 800);
            break;

        case 2:
            // Show liner notes
            polaroidContainer.classList.remove('active');
            setTimeout(() => {
                linerNotesContainer.classList.add('active');
            }, 400);
            break;

        case 3:
            // Would navigate to player
            alert('🎵 Navigating to player...');
            break;
    }
}

function resetDemo() {
    currentStep = 0;
    initialPrompt.classList.remove('fade-out', 'hidden');
    polaroidContainer.classList.remove('active');
    linerNotesContainer.classList.remove('active');

    // Reset polaroid image animation
    const polaroidImage = document.getElementById('polaroid-image');
    polaroidImage.style.animation = 'none';
    setTimeout(() => {
        polaroidImage.style.animation = '';
    }, 10);
}

document.getElementById('reset-demo').addEventListener('click', resetDemo);
document.getElementById('next-step').addEventListener('click', nextStep);
