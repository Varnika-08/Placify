/**
 * PLACIFY - Aptitude Test Engine
 * Handles countdown timer, question pagination, palette status, and submission.
 */

document.addEventListener('DOMContentLoaded', () => {
  const testForm = document.getElementById('aptitudeTestForm');
  if (!testForm) return;

  const totalQuestions = parseInt(testForm.dataset.totalQuestions || '10');
  let currentQIndex = 0;
  const questionCards = document.querySelectorAll('.question-card');
  const paletteBtns = document.querySelectorAll('.palette-btn');
  const prevBtn = document.getElementById('prevQBtn');
  const nextBtn = document.getElementById('nextQBtn');
  const timerDisplay = document.getElementById('testTimerDisplay');
  const timeTakenInput = document.getElementById('timeTakenInput');

  let durationSeconds = parseInt(testForm.dataset.durationSeconds || '600');
  const totalDuration = durationSeconds;

  // Question Navigation
  function showQuestion(index) {
    questionCards.forEach((card, i) => {
      card.style.display = (i === index) ? 'block' : 'none';
    });

    paletteBtns.forEach((btn, i) => {
      btn.classList.toggle('active', i === index);
    });

    if (prevBtn) prevBtn.disabled = (index === 0);
    if (nextBtn) {
      if (index === totalQuestions - 1) {
        nextBtn.innerHTML = '<i class="bi bi-check2-circle"></i> Review';
      } else {
        nextBtn.innerHTML = 'Next <i class="bi bi-chevron-right"></i>';
      }
    }
    currentQIndex = index;
  }

  // Palette Click Handlers
  paletteBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetIndex = parseInt(btn.dataset.index);
      showQuestion(targetIndex);
    });
  });

  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      if (currentQIndex > 0) showQuestion(currentQIndex - 1);
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      if (currentQIndex < totalQuestions - 1) {
        showQuestion(currentQIndex + 1);
      }
    });
  }

  // Radio button selection updates palette color
  const radioInputs = testForm.querySelectorAll('input[type="radio"]');
  radioInputs.forEach(radio => {
    radio.addEventListener('change', () => {
      const qIndex = parseInt(radio.closest('.question-card').dataset.index);
      if (paletteBtns[qIndex]) {
        paletteBtns[qIndex].classList.add('answered');
      }
    });
  });

  // Countdown Timer
  const timerInterval = setInterval(() => {
    durationSeconds--;
    if (timeTakenInput) {
      timeTakenInput.value = totalDuration - durationSeconds;
    }

    const minutes = Math.floor(durationSeconds / 60);
    const seconds = durationSeconds % 60;
    if (timerDisplay) {
      timerDisplay.textContent = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
      if (durationSeconds <= 60) {
        timerDisplay.classList.add('text-danger', 'fw-bold');
      }
    }

    if (durationSeconds <= 0) {
      clearInterval(timerInterval);
      alert('Time is up! Your aptitude test will be automatically submitted.');
      testForm.submit();
    }
  }, 1000);

  // Form Submit validation
  testForm.addEventListener('submit', (e) => {
    const answeredCount = testForm.querySelectorAll('input[type="radio"]:checked').length;
    if (answeredCount < totalQuestions) {
      const proceed = confirm(`You have answered ${answeredCount} of ${totalQuestions} questions. Are you sure you want to submit?`);
      if (!proceed) {
        e.preventDefault();
        return;
      }
    }
    clearInterval(timerInterval);
  });

  // Initialize first question
  showQuestion(0);
});
