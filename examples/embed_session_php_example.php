<?php
/**
 * نمونه واقعی ادغام گجت چت با سیستم PHP موجود (مثل یک ERP یا CRM داخلی)
 * این فایل را به جای صفحه اصلی سیستم خود در نظر بگیرید
 */
session_start();

// فرض: کاربر قبلاً با سیستم لاگین شما وارد شده
if (!isset($_SESSION['user'])) {
    header('Location: /login.php');
    exit;
}

$user = $_SESSION['user'];
// $user = ['username' => 'r.mohammadi', 'full_name' => 'رضا محمدی', 'department' => 'تعمیرات', 'job_title' => 'سرپرست'];
?>
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<title>سیستم داخلی شرکت</title>
<style>
  body{font-family:Tahoma,sans-serif;direction:rtl;background:#f5f5f5;margin:0;padding:20px}
  .header{background:#1a6b5c;color:white;padding:14px 20px;border-radius:8px;margin-bottom:16px}
</style>
</head>
<body>

<div class="header">
  <h2>خوش آمدید، <?= htmlspecialchars($user['full_name']) ?></h2>
</div>

<p>این صفحه‌ای از سیستم PHP داخلی شماست. کوکی Session شما (<code>PHPSESSID</code>)
به‌طور خودکار به گجت چت ارسال می‌شود — کاری از طرف شما لازم نیست، فقط باید این
endpoint را در بک‌اند PHP خود بسازید:</p>

<!--
═══════════════════════════════════════════════════════════════
   این endpoint را جداگانه در فایل api/me.php قرار دهید
   تا دستیار هوشمند بتواند هویت کاربر را از کوکی session تأیید کند:
═══════════════════════════════════════════════════════════════

<?php
// api/me.php
session_start();
header('Content-Type: application/json');

if (!isset($_SESSION['user'])) {
    http_response_code(401);
    echo json_encode(['error' => 'not authenticated']);
    exit;
}

echo json_encode([
    'username'   => $_SESSION['user']['username'],
    'name'       => $_SESSION['user']['full_name'],
    'department' => $_SESSION['user']['department'],
    'title'      => $_SESSION['user']['job_title'],
]);
?>

سپس در فایل .env بک‌اند دستیار هوشمند:
EXTERNAL_SESSION_VERIFY_URL=http://your-php-system.local/api/me.php
═══════════════════════════════════════════════════════════════
-->

<!-- گجت چت — کوکی session به صورت خودکار با credentials:'include' ارسال می‌شود -->
<script
  src="http://localhost:8000/static/widget.js"
  data-api="http://localhost:8000"
  data-color="#1a6b5c"
  data-position="left">
</script>

</body>
</html>
