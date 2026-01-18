window.addEventListener('DOMContentLoaded', () => {
  const toggle = document.createElement('div');

  // Safe read from localStorage
  let stored = localStorage.getItem('theme');
  let theme = '🌞'; // default = light

  if (stored) {
    stored = JSON.parse(stored);
    theme = stored.theme || '🌞';
  }

  // Apply theme
  if (theme === '🌑') {
    document.body.classList.add('dark');
  }

  toggle.innerText = theme;

  // Styles
  toggle.style.position = 'fixed';
  toggle.style.right = '1rem';
  toggle.style.top = '50%';
  toggle.style.transform = 'translateY(-50%)';
  toggle.style.padding = '0.6rem';
  toggle.style.cursor = 'pointer';
  toggle.style.fontSize = '1.2rem';
  toggle.style.userSelect = 'none';

  document.body.appendChild(toggle);

  // Toggle logic
  toggle.onclick = () => {
    const isDark = document.body.classList.toggle('dark');

    const newTheme = isDark ? '🌑' : '🌞';
    toggle.innerText = newTheme;

    localStorage.setItem(
      'theme',
      JSON.stringify({ theme: newTheme })
    );
  };
});
