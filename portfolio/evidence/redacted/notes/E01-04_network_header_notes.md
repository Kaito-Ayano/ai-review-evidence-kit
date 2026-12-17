# E01-04 网络请求与响应头记录（脱敏）

版本：v0.1  
状态：frozen  
更新：2026-12-16  
case_id：01

## 观察

- 请求返回：HTTP 200。
- 响应头包含：`content-disposition: attachment`。
- 页面同时报错：`Loading CSS chunk failed`。
- 判断：响应体存在，不是 404/500；不能只凭 CSS 报错定因，需要结合浏览器对照与最小恢复动作。

## 脱敏后的响应头摘录（来自 E01-06 工单首条消息）

```text
HTTP/1.1 200
content-type: text/css; charset=utf-8
content-disposition: attachment; filename="14725.c637fff6.css"
x-cache-status: HIT
age: 376887
```

另一个 `12474.d557504b.css` 同样带 `content-disposition: attachment`（`age: 376884`）。

## 脱敏

- URL、appId、assistantId、账号与工单号未收录。
- 本文件为排查记录摘要，不替代原始网络抓包；原始材料留在受控目录。