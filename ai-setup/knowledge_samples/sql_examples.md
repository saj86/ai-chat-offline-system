# نمونه SQL برای آموزش

## خرابی این ماه:
SELECT equipment_name, COUNT(*) as count FROM work_orders
WHERE MONTH(created_date)=MONTH(NOW()) GROUP BY equipment_name ORDER BY count DESC;

## قطعات بحرانی کمبود:
SELECT part_name, current_stock, reorder_point FROM spare_parts
WHERE current_stock <= reorder_point AND is_critical=1;

## روند تولید هفتگی:
SELECT WEEK(date) as week, SUM(produced) as total,
ROUND(SUM(rejected)/SUM(produced)*100,2) as rejection_pct
FROM production_log GROUP BY week ORDER BY week;
