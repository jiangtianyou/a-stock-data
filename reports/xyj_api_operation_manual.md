# 小幺鸡（xiaoyaoji）接口管理平台 · API 操作手册

> 整理时间：2026-10-21 · 适用实例：http://39.98.231.198:8080（自建小幺鸡）
> 用途：通过 HTTP API 自动化创建/更新/删除接口文档，替代网页手工录入
> 配套脚本：`scripts/xyj_api.py`（平台 API 封装）、`scripts/xyj_create_apis.py`（批量创建示例）

---

## 一、平台与鉴权

| 项 | 内容 |
|---|---|
| 平台类型 | 小幺鸡 xiaoyaoji（`/doc/2llcK1LvR` 页面 title 含 xiaoyaoji.cn） |
| 鉴权方式 | Cookie 会话：`JSESSIONID` + `x-token`（登录后从浏览器复制） |
| 当前项目 | 幻铸商城，projectId = `2ll5VoDX3` |
| 当前目录 | 前台接口，catalogId = `2llUrlUc0`（sys.folder 类型） |
| 请求格式 | `application/x-www-form-urlencoded; charset=UTF-8`（**必须带 charset**） |
| 响应格式 | JSON：`{"code":0,"data":...,"errorMsg":""}`，code=0 成功 |

### 通用请求头

```
Cookie: JSESSIONID={会话ID}; x-token={令牌}
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
X-Requested-With: XMLHttpRequest
Referer: http://39.98.231.198:8080/doc/{任意docId}
User-Agent: Mozilla/5.0 ...
```

> ⚠️ **会话有效期**：JSESSIONID/x-token 过期后所有写操作返回登录页 HTML，需重新从浏览器复制。

---

## 二、核心 API

### 1. 新建文档 `POST /doc/`

| 参数 | 必选 | 说明 |
|---|:--:|---|
| name | ✅ | 文档名 |
| parentId | ✅ | 父目录 ID（挂在根目录传项目根 docId） |
| projectId | ✅ | 项目 ID |
| type | ✅ | 文档类型：`sys.http`（HTTP 接口）/ `sys.folder`（目录）/ `sys.md`（Markdown）/ `sys.websocket` |

响应 data = 新文档 docId，编辑页地址 `/doc/{docId}/edit`。

```
POST /doc/  name=01-登录&parentId=2llUrlUc0&projectId=2ll5VoDX3&type=sys.http
→ {"code":0,"data":"2m22m1Y92","errorMsg":""}
```

### 2. 保存文档内容 `POST /doc/{docId}`

| 参数 | 必选 | 说明 |
|---|:--:|---|
| name | ✅ | 文档名 |
| comment |  | 备注（修订说明） |
| content | ✅ | 内容 JSON **字符串**（结构见第三节） |

```
POST /doc/2m22m1Y92  name=01-登录&comment=&content={...JSON字符串...}
→ {"code":0,"data":1,"errorMsg":""}
```

### 3. 删除文档 `POST /doc/{docId}`（表单模拟 DELETE）

```
POST /doc/{docId}  _method=DELETE
→ {"code":0,"data":1,"errorMsg":""}
```

### 4. 重命名 `POST /doc/{docId}`（只传 name 即为改名）

```
POST /doc/{docId}  name=新名称
```

### 5. 其他辅助端点（前端逆向所得）

| 端点 | 说明 |
|---|---|
| `GET /doc/root/{projectId}` | 项目根文档列表 |
| `GET /project/list` | 项目列表 |
| `POST /doc/copy` | 复制文档 |
| `POST /doc/sort` | 拖拽排序 |
| `GET /doc/history/{docId}` | 文档历史版本 |
| `GET /attach/{docId}?projectId=` | 文档附件 |
| `POST /share` | 创建分享链接 |

---

## 三、sys.http content 结构

content 是**嵌套 JSON 字符串**（保存时二次 stringify）：

```json
{
  "requestMethod": "GET",            // GET / POST / PUT / DELETE
  "url": "/mall/order/create",       // 请求路径（支持 {pathVar} 与 $envVar$ 占位）
  "dataType": "X-WWW-FORM-URLENCODED", // 请求体编码：X-WWW-FORM-URLENCODED / JSON / FORM-DATA
  "contentType": "JSON",             // 响应类型：JSON / XML / TEXT / HTML / IMAGE / BINARY
  "status": "有效",                  // 状态标签（取自项目全局 status 配置）
  "description": "<p>富文本描述（HTML）</p>",
  "requestArgs": [
    {
      "id": "a1",                    // 唯一 ID（任意字符串，同级不重复）
      "name": "productId",
      "require": "true",             // "true" / "false"（字符串）
      "type": "int",                 // string / int / long / double / boolean / array / object / file
      "value": "",                   // 默认值
      "description": "商品ID",
      "children": []                 // 子参数（object/array 类型嵌套）
    }
  ],
  "requestHeaders": [ { "id": "h1", "name": "X-Mall-Ticket", "require": "true", "type": "string", "value": "", "description": "商城会话凭证", "children": [] } ],
  "responseArgs":   [ { "id": "r1", "name": "orderNo", "require": "", "type": "string", "value": "", "description": "订单号", "children": [] } ],
  "responseHeaders": []
}
```

**要点**：
- 每个 arg 必须带 `children: []` 与不重复的 `id`（前端排序依赖）
- `require` 是字符串 `"true"`，不是布尔
- responseArgs 的 require 一般留空
- description 支持 HTML（`<p>`、`<b>`、`<br/>`、表格等富文本标签）

---

## 四、编码坑（必读）

**中文乱码问题**：`Content-Type` 必须显式带 `; charset=UTF-8`。

| 写法 | 结果 |
|---|---|
| `application/x-www-form-urlencoded`（不带 charset） | description 中文按 ISO-8859-1/GBK 解码 → **乱码入库**（URL 与纯 ASCII 参数字段不乱） |
| `application/x-www-form-urlencoded; charset=UTF-8` | ✅ 正常 |

验证方法：保存后 `GET /doc/{docId}` 拉 HTML，`utf-8` 解码后 grep 中文关键词。

---

## 五、Python 封装用法（scripts/xyj_api.py）

```python
from xyj_api import post_form, BASE

# 1. 新建
st, body = post_form("/doc/", {"name": "01-登录", "parentId": "2llUrlUc0",
                                "projectId": "2ll5VoDX3", "type": "sys.http"})
doc_id = json.loads(body)["data"]

# 2. 保存内容
post_form(f"/doc/{doc_id}", {
    "name": "01-登录",
    "comment": "",
    "content": json.dumps(content_obj, ensure_ascii=False),  # 二次 stringify
})

# 3. 删除
post_form(f"/doc/{doc_id}", {"_method": "DELETE"})
```

**批量创建模板见 `xyj_create_apis.py`**：APIS 列表（name + content dict）→ 循环 create + save → 输出 docId 映射表。

### 已创建的 15 个前台接口 docId（幻铸商城/前台接口）

| docId | 名称 | docId | 名称 |
|---|---|---|---|
| 2m22m1Y92 | 01-游戏APP入口登录 | 2m26dsKbR | 08-计费点商品列表 |
| 2m23JQTAg | 02-游客态 | 2m27CgkfM | 09-创建充值订单 |
| 2m23qvRAT | 03-商城登录（手机号） | 2m27jmRqd | 10-支付回调（占位） |
| 2m24NHOsM | 04-登出 | 2m28K1zoF | 11-我的充值订单 |
| 2m24y6Wou | 05-当前会话查询 | 2m28seZ6m | 12-订单详情 |
| 2m25XAVKh | 06-区服列表 | 2m29QeHhT | 13-积分余额 |
| 2m266Ns5F | 07-游戏分类列表 | 2m2A0BQ3r | 14-执行签到 |
| | | 2m2AXdxnO | 15-签到记录 |

---

## 六、注意事项

1. **幂等性**：新建接口无幂等保护，重跑批量脚本会**重复创建**。更新已有内容应直接 `POST /doc/{docId}` 覆盖，不要重新 create。
2. **会话续期**：JSESSIONID 长期有效性与服务器配置相关，失效后所有 API 返回 302/登录页，需重新从浏览器取 Cookie。
3. **目录树获取**：`GET /doc/{项目首页docId}` 的 HTML 中 `li.name-item` 元素带 `data-id`（目录/文档 ID）、`data-name`、`data-type`，可解析出完整目录结构。
4. **type=sys.folder** 的目录也是文档（有 docId），接口挂载时 parentId 传目录的 data-id。
5. **排序**：新建文档默认 sort=100；如需调整用 `POST /doc/sort`。
6. **验证渲染**：保存后务必 `GET /doc/{docId}` 检查 URL、参数名、描述文本是否都在页面 HTML 中（部分字段在前端 Vue 渲染，但原始 JSON 内嵌在 `var doc = {...}` 中可直接 grep）。
