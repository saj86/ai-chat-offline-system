# راهنمای ادغام SSO با سیستم‌های مختلف

## ══════════════════════════════════
## روش ۱ — سیستم دارای JWT
## ══════════════════════════════════

### در سیستم اصلی (هر زبانی):
```javascript
// وقتی کاربر لاگین کرد، توکن را به widget بده
const userToken = getCurrentUserJWT(); // توکن سیستم خودت
```

### در HTML صفحه:
```html
<script
  src="http://your-server:8000/static/widget.js"
  data-api="http://your-server:8000"
  data-token="<%= currentUser.jwt_token %>"
  data-color="#1a6b5c">
</script>
```

### در .env:
```
EXTERNAL_JWT_SECRET=همان-secret-سیستم-اصلی
EXTERNAL_JWT_USERNAME_FIELD=username
```

---

## ══════════════════════════════════
## روش ۲ — PHP با Session
## ══════════════════════════════════

### یک endpoint در PHP بساز:
```php
<?php
// /api/me.php — اطلاعات کاربر فعلی
session_start();
if (!isset($_SESSION['user'])) {
    http_response_code(401);
    exit;
}
header('Content-Type: application/json');
echo json_encode([
    'username'   => $_SESSION['user']['username'],
    'name'       => $_SESSION['user']['full_name'],
    'department' => $_SESSION['user']['department'],
    'title'      => $_SESSION['user']['job_title'],
]);
```

### در .env:
```
EXTERNAL_SESSION_VERIFY_URL=http://your-php-system.com/api/me.php
SESSION_FIELD_USERNAME=username
SESSION_FIELD_NAME=name
SESSION_FIELD_DEPT=department
SESSION_FIELD_TITLE=title
```

### در HTML:
```html
<!-- کوکی session خودکار ارسال می‌شود -->
<script
  src="http://your-server:8000/static/widget.js"
  data-api="http://your-server:8000"
  data-color="#1a6b5c">
</script>
```

---

## ══════════════════════════════════
## روش ۳ — Django با Session
## ══════════════════════════════════

### در Django views.py:
```python
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

@login_required
def api_me(request):
    user = request.user
    return JsonResponse({
        'username':   user.username,
        'name':       user.get_full_name(),
        'department': getattr(user, 'department', ''),
        'title':      getattr(user, 'job_title', ''),
    })
```

### در urls.py:
```python
path('api/me/', views.api_me, name='api_me'),
```

### در .env:
```
EXTERNAL_SESSION_VERIFY_URL=http://your-django.com/api/me/
```

---

## ══════════════════════════════════
## روش ۴ — ASP.NET با Cookie
## ══════════════════════════════════

### در Controller:
```csharp
[Authorize]
[HttpGet("api/me")]
public IActionResult GetCurrentUser()
{
    return Ok(new {
        username   = User.Identity.Name,
        name       = User.FindFirst("FullName")?.Value,
        department = User.FindFirst("Department")?.Value,
        title      = User.FindFirst("JobTitle")?.Value
    });
}
```

### در .env:
```
EXTERNAL_SESSION_VERIFY_URL=http://your-aspnet.com/api/me
```

---

## ══════════════════════════════════
## روش ۵ — Active Directory / LDAP
## ══════════════════════════════════

### در .env:
```
LDAP_SERVER=ldap://192.168.1.10
LDAP_DOMAIN=company.local
LDAP_BASE_DN=DC=company,DC=local
LDAP_USERNAME_ATTR=sAMAccountName
```

### در HTML — فرم لاگین خودکار نمایش داده می‌شود:
```html
<script
  src="http://your-server:8000/static/widget.js"
  data-api="http://your-server:8000">
</script>
<!-- کاربر یوزر و پسورد AD خود را وارد می‌کند -->
```

### یا از طریق backend خودت:
```python
# وقتی کاربر با AD لاگین کرد، یک chat token بگیر
import requests

def get_chat_token(username, password):
    resp = requests.post(
        'http://your-server:8000/api/sso/ldap',
        json={'username': username, 'password': password}
    )
    return resp.json()['access_token']
```

---

## ══════════════════════════════════
## روش ۶ — اپ موبایل (API Key)
## ══════════════════════════════════

### در .env:
```
VALID_API_KEYS=mobile-key-abc123,tablet-key-def456
```

### در React Native / Flutter:
```javascript
// React Native
const getChatToken = async (user) => {
  const resp = await fetch('http://your-server:8000/api/sso/apikey', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': 'mobile-key-abc123'
    },
    body: JSON.stringify({
      username:   user.username,
      name:       user.fullName,
      department: user.department,
      title:      user.jobTitle
    })
  });
  const data = await resp.json();
  return data.access_token; // این را در SecureStorage ذخیره کن
};
```

---

## ══════════════════════════════════
## تنظیم اطلاعات کاربر برای widget
## (روش جهانی — برای همه سیستم‌ها)
## ══════════════════════════════════

```html
<!-- قبل از لود widget، اطلاعات کاربر را inject کن -->
<script>
window._AI_WIDGET_USER = {
  username:   "<?= $currentUser->username ?>",
  name:       "<?= $currentUser->fullName ?>",
  department: "<?= $currentUser->department ?>",
  title:      "<?= $currentUser->jobTitle ?>"
};
</script>
<script
  src="http://your-server:8000/static/widget.js"
  data-api="http://your-server:8000"
  data-apikey="your-api-key-here">
</script>
```
