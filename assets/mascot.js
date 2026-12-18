(function () {
  var bubble = document.getElementById('mm-bubble');
  var mascot = document.getElementById('mm-img');

  if (!bubble || !mascot) return;

  var messages = [
    'こんにちは！水無瀬の魚豆知識へようこそ！',
    '今日はどんな魚に出会った？',
    '気になる魚を検索してみてね！',
    '海の生き物って面白いよね！'
  ];

  var index = 0;
  var timer;

  function showMessage() {
    bubble.textContent = messages[index];
    bubble.classList.add('is-open');
    index = (index + 1) % messages.length;

    clearTimeout(timer);
    timer = setTimeout(function () {
      bubble.classList.remove('is-open');
    }, 5000);
  }

  mascot.addEventListener('click', showMessage);

  setTimeout(showMessage, 2000);
})();