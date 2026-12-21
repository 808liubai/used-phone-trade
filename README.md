# used-phone-trade

给 **DeepSeek Harness / dsh-go** 用的「二手手机生意」技能：收机报价、验机定级、修机/刷机判断、回收上架、售后话术、利润与库存核算。

> 这是一个面向二手手机经营者（个人背包客、小门店、兼职倒卖）的**经营助手**，不是自动交易机器人。登录、发布、付款、回复买家等操作仍由你本人在平台确认。

## 能做什么

- **收货报价**：按整备成本、平台费、售后预留、目标利润反推最高收货价。
- **验机定级**：来源与账号锁、外观、屏幕、电池、功能、拆修/进水逐项检查。
- **修机/刷机**：故障判断、维修经济性、刷机前检查、失败处理、刷后验收。
- **回收/出售**：闲鱼/转转文案、砍价话术、发货与售后条款、纠纷处理。
- **记账**：库存台账、利润、资金占用、周转、亏损单和慢销机汇总。

## 安装

### 1. 复制技能目录

在运行 DSH 的机器上（手机本机引擎、电脑或远程主机都可以）：

```bash
git clone https://github.com/<你的用户名>/used-phone-trade.git
mkdir -p ~/.dsh/skills
cp -r used-phone-trade ~/.dsh/skills/
```

如果你把仓库下载成了 zip，解压后把 `used-phone-trade` 文件夹放到 `~/.dsh/skills/` 下即可。最终路径应为：

```text
~/.dsh/skills/used-phone-trade/SKILL.md
```

### 2. 确认技能被识别

新开一个对话，直接说：

> 帮我收一台 iPhone 13 128G 国行，电池 82%，屏有划痕，卖家要 2000，能收吗？

也可以明确说「用 `used-phone-trade` 技能帮我算一下这台手机的利润」。

DSH 会自动根据 `SKILL.md` 里的 `description` 匹配任务；不需要手动导入数据库。

## 使用示例

- 「iPhone 13 128G 国行，电池 82%，屏有划痕，卖家要 2000，同款成交 2300–2500，能收吗？」
- 「红米 K60 一直重启，先怎么排查？值不值得修？」
- 「帮我写一台小米 14 的闲鱼文案，带发图清单。」
- 「这台机刷机前要检查什么？会不会丢数据？」
- 「用 `~/workspace/phone-resale/inventory.csv` 汇总这个月利润。」

## 利润计算脚本

```bash
# 按售价算利润
python3 scripts/profit.py calc \
  --buy 1200 --parts 100 --shipping-out 15 \
  --fee-rate 0.6% --reserve-rate 3% --sell 1800

# 反推：要赚 250 元，最低挂多少
python3 scripts/profit.py calc \
  --buy 1200 --parts 100 --shipping-out 15 \
  --fee-rate 0.6% --reserve-rate 3% --target-profit 250

# 汇总库存台账
python3 scripts/profit.py summary --file ~/workspace/phone-resale/inventory.csv
```

首次建立台账：

```bash
mkdir -p ~/workspace/phone-resale
cp templates/inventory.csv ~/workspace/phone-resale/inventory.csv
```

`inventory-example.csv` 是带示例数据的版本，不要把它当真实台账提交到公开仓库。

## 目录结构

```text
used-phone-trade/
├── SKILL.md                 # 技能入口：用途、红线、任务路由、输出约定
├── README.md
├── LICENSE
├── references/
│   ├── inspection.md        # 验机与定级
│   ├── repair-flashing.md   # 修机与刷机
│   ├── pricing.md           # 报价、利润、库存
│   └── buy-sell.md          # 回收、上架、售后
├── scripts/
│   └── profit.py            # 利润/报价/台账汇总
└── templates/
    ├── inspection-report.md
    ├── listing-xianyu.md
    ├── intake-receipt.md
    ├── flashing-log.md
    ├── inventory.csv
    └── inventory-example.csv
```

## 说明与边界

- 本仓库只包含技能文本、脚本和模板，**不包含**任何第三方付费课程的视频、目录、讲义或学习笔记。
- 如果你要添加自己的学习资料，请先确认你有权公开；不要把他人的课程内容直接放进公开仓库。
- 不提供绕过 Apple ID/激活锁、Google FRP、厂商账号锁、运营商锁、MDM 的方法，也不教改 IMEI、伪造序列号或处理来源不明的设备。
- 平台手续费、售后规则、验机标准会变化，请以平台当前页面和当地门店为准。
- 维修有风险：拆机、刷机、换主板前先备份并确认授权；没有把握的机器建议送修。
- 本技能不构成法律、财务或投资建议。

## 开源协议

MIT License。见 [LICENSE](LICENSE)。

欢迎提交 Issue / PR 改进检查清单、话术、模板和计算逻辑；提交前请先运行一次脚本自测，并确认没有包含个人经营数据或第三方版权内容。
