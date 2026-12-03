const ballot = document.querySelector('#votacao');
const choice = document.querySelector('#choice');
const submitButton = ballot.querySelector('button[type="submit"]');

function showChoice() {
  const selected = ballot.querySelector('input[name="filme"]:checked');
  choice.textContent = selected ? selected.dataset.title : 'Selecione um filme';
  submitButton.disabled = !selected;
}

ballot.addEventListener('change', showChoice);
window.addEventListener('pageshow', showChoice);
showChoice();
