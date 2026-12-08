"""Shared password visibility controls for the standalone admin pages."""

import re

_PASSWORD_INPUT = re.compile(r'<input id="([^"]+)" type="password"[^>]*>')

_SCRIPT = """
<script>
document.addEventListener('click', function (event) {
  const button = event.target.closest('button[data-password-toggle]');
  if (!button) return;
  const input = document.getElementById(button.getAttribute('aria-controls'));
  const show = input.type === 'password';
  input.type = show ? 'text' : 'password';
  button.textContent = show ? 'پنهان‌سازی رمز' : 'نمایش رمز';
});
</script>
"""


def password_controls(markup: str) -> str:
    return _PASSWORD_INPUT.sub(
        lambda match: (
            f'{match[0]}<button type="button" class="password-toggle" data-password-toggle '
            f'aria-controls="{match[1]}">نمایش رمز</button>'
        ),
        markup,
    )


def password_visibility_script(page: str) -> str:
    return page.replace(
        "</head>",
        "<style>.password-toggle{margin-block:4px 8px;border-radius:0}</style></head>",
        1,
    ).replace("</body>", _SCRIPT + "</body>", 1)
