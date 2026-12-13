# 安全策略 / Security Policy

## 支持的版本

| 版本 | 支持状态 |
| --- | --- |
| 1.0.x | ✅ 接受安全报告 |

## 报告安全问题

**请不要通过公开 Issue 报告安全漏洞。**

请使用 GitHub 的私有漏洞报告功能：

1. 打开 [Security 标签页](https://github.com/xmuiewst/odemis-tiff-analyser-install/security)
2. 点击 **Report a vulnerability**
3. 填写复现步骤与影响范围

通常在 7 个工作日内回复。

### 报告时请包含

- 受影响的版本（`ODEMIS-Analyser.exe --selftest` 会输出组件版本）
- 复现步骤
- 影响评估（例如能否读取任意文件、能否执行代码）

## 范围内的安全问题

本软件在本地处理用户指定的 TIFF 文件，主要攻击面来自**恶意构造的输入文件**：

- 解析 TIFF / OME-XML 时的内存破坏或越界读取（来自 tifffile、imagecodecs、libexpat）
- XML 外部实体注入
- 处理超大或不合法数据立方时的资源耗尽

## 范围外

- 需要本机已有管理员权限才能利用的问题
- 第三方依赖自身已公开披露、且上游已修复的漏洞（请直接向上游报告，本仓库通过 Dependabot 跟进）
- 未签名的可执行文件被 Windows SmartScreen 提示（见下文）

## 关于代码签名

当前发布的便携版**未做代码签名**，首次运行时 Windows SmartScreen 可能提示未知发布者。这不是安全缺陷，但确实降低了用户对文件来源的信心。

在此之前，请通过以下方式校验下载完整性：

```powershell
Get-FileHash .\ODEMIS-Analyser-portable.zip -Algorithm SHA256
```

将结果与 Release 页面公布的 SHA256 比对。

## 依赖安全

本仓库启用了：

- Dependabot 依赖告警与自动安全更新
- CodeQL 静态代码扫描
- Secret scanning（含推送保护）

---

# Security Policy (English)

## Supported versions

| Version | Supported |
| --- | --- |
| 1.0.x | ✅ |

## Reporting a vulnerability

**Please do not open a public issue for security problems.**

Use GitHub private vulnerability reporting: open the [Security tab](https://github.com/xmuiewst/odemis-tiff-analyser-install/security) and click **Report a vulnerability**.

Expect a reply within about seven working days.

### Please include

- Affected version (`ODEMIS-Analyser.exe --selftest` prints component versions)
- Steps to reproduce
- Impact assessment (for example arbitrary file read or code execution)

## In scope

The application processes user-supplied TIFF files locally, so the main attack surface is **malicious input**:

- Memory corruption or out-of-bounds reads while parsing TIFF and OME-XML (tifffile, imagecodecs, libexpat)
- XML external entity injection
- Resource exhaustion on oversized or malformed data cubes

## Out of scope

- Issues requiring existing administrator rights
- Vulnerabilities already public in third-party dependencies and fixed upstream (report those upstream; this repository tracks them through Dependabot)
- SmartScreen warnings about the unsigned executable (see below)

## About code signing

The portable build is **not code signed**, so SmartScreen may warn about an unknown publisher on first run. That is not a security defect, but it does reduce confidence in the file's origin.

Until signing is in place, verify downloads with:

```powershell
Get-FileHash .\ODEMIS-Analyser-portable.zip -Algorithm SHA256
```

and compare against the SHA256 published on the release page.

## Dependency security

This repository enables Dependabot alerts and security updates, CodeQL static analysis, and secret scanning with push protection.
