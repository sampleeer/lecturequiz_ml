#!/bin/zsh
cd "${0:A:h}" || exit 1
if [[ ! -x ../.mlx/bin/python || ! -d ../model ]]; then
  echo 'Не найдена модель MLX. Для автономного тренажёра откройте demo/index.html.'
  exit 1
fi
echo 'Введите курс, номер лекции, число вопросов и номер варианта.'
echo 'По умолчанию — Николенко, лекция 1, 5 вопросов, вариант 42.'
read -r 'request?Запрос > '
request=${request:-Николенко, лекция 1, 5 вопросов, вариант 42}
target=$(mktemp -d "$PWD/draft-XXXXXX") || exit 1
../.mlx/bin/python local.py "$request" --out "$target/questions.json" || exit 1
echo "Сохранено в $target/questions.json"
echo 'Перед использованием проверьте формулировки и варианты.'
