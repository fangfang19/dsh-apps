window.__ModuleLoader__.load({
  id: 'dsh-apps',
  factory: function (require) {
    const react = require('react')
    const h = react.createElement

    /* 侧边栏入口 id，同时是 main 键控面板的 key。 */
    const PANEL_ID = 'apps'

    /* 排在「AI员工」(-1) 之后、「插件」(0 附近) 之前。 */
    const PARENT_ORDER = -0.5

    const inject = ['slots']

    /* ---------------------------------------------------------- 数据 */

    /**
     * 应用清单在构建时从 apps/registry.json 内联到下面这段常量。
     * host 半与 client 半是不同上下文，跨端 ctx 传值不可靠，所以清单跟着客户端产物走。
     * 改完 registry.json 后跑 `npm run build` 重新生成。
     */
    const CATALOG = /* @catalog:start */[
  {
    "id": "scrm",
    "name": "微盛AI企微管家",
    "tag": "客户运营",
    "summary": "企业微信 AI 工作台。按获客、转化、洞察、分析与日常操作分组，每组配好了现成提问。",
    "category": "私域运营",
    "icon": "building",
    "avatar": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAYAAABV7bNHAAAMVElEQVR4nNxce3BU1Rn/nbubZJNsEh6BEAiQlzFPRB5KUEBFx3bG+ABm6oxifYAtQx210/r6w9Z2RkenozjFgRFQZ3DstCVCITpjKwJVRCvBCEkgCY8QCGRDBAN5LMnuPf3O2bub3c2+994E+M3cfPe799xzvvO73/fdc87dGzNGGM1d/GbmVGeBoRScFZLMocMTOecZjLEkzmWxy4yhG2CdKuenFcaPOjkak0zKgbxM9i1GEAwGo8VmLwBPqAJjd1Pfb6cWk7wb5ZoR/jLoeS7J2wWVf5ZoUbZPH8OOw0AYRlBzJ3+Mgy9nnEgxEETYLqawzUUT2fswALoS1PIjT1cd6jOMKavJ8okBXcM42Uk35B3lorLmuuvYRegE3QhqtvHnyMqXyN4MjC66GdirRVnsDeiAuAlqPsfvgYrX6O6V4woCkVQPBS8WTWA1iANxEdTU4fwrB/vNCIdSVJKejmtLJpmeQoyIiSBKwDNVlW+kp8ls7ldZIDtH/TxntYqCFZTI6xAloibosI0vZZx/SA1bghl4Jeq0b+eMPVySxaoRBZRoCh+x8V+Tz26hXQv8DLnSdXlDyXbZhygQMUFHOvjTFM/rREvuu8K1P1eTzlW+TvQFESKiEBOsS3KuIdC0ZlVxFlsftly4AofP8KWcybC65sA4W1YyOXROCklQPT2tFCf2kWNaPKWvlqwcgU5eZHcqqCwP8XQzIwQUJ9/IvRMy9ytwleuUNixwYiPtzkEQBE3SDWfFIBCzcY2DnGq26GuI88NxqIPfw1S+AyOAw8d7cfhEDxpJulGan+rZX7I4CyMBrrCqiknDpyUBCWo4yw+R+5UzOVSHJ3b10g+f6EX15zYipweRYOmdWR5phD1CF3O3smxWEZag+rM0K+f8dbfO/QrFowtvqd45RExJvhUV45rwjw83oWK6icqp2jUU+WmlONTmxJJHVuNjItNdXniUt4fpaR8x9nx5tu8qgA9B37Tw9FQrb6NFLt2XLD4mYqq1juJSI9C+xSUjwEMPPgh77pNEbqfUhScZEnqMdff0YNo8r/UkH4IOtjtfJld7RY9ZtLf8+AubxwvKEraj4euPEBOmLAMmL5O7gqAlIvR0tFOb/f9hxhTTn9xNmn0JZKuHFH2kmxwRHuaGF3Dou3rEDPK6hxaY0Z/3KxfhzCuJ62SvxoGHII8HHWznjxF/70FHbKWwEqElyEmofx4HGxqgB2aUlWGw/HWZy15aWYCSvFToCoU9PiPbtcbt8SCaTiyXbOkZWjtdYTWTfYS/BSFnVnGulLM16Y3aI604QJs/BNEV6Ztp7wG8uuEYNr82Q1e7ada/nPYkQZKTgx08nzv4MT1jWXiP2HBmiysh+xGy8r7bPPvhIEg60NSKDdt2+xxftupNbNk/WXroi0/kQ0/7B50DhXOmWY5JD+IO9V45KPBQFr8U5DxA+SGjpQ8faNPBlfffhhVETLQQRIpNXLvxX7s9RB3dsw4lFW+5hg062e2WJoXe5QFr5FSDi5d6crFEGzjFKbdqobV18ztEzqeyc9++/8eYyPGHqEPUJeqsa2zBjAxX6Ioxll72u8KM3S3qlQR5Xu55scj89GjOuwl6ZL5DdmTd849Cb4g6Rd1Hvnp/qE2d7JfnmYsT5YdT/GYiLEkogj0eREZzXkCE1959+1BRkIMdX34PvVGzt07WPTE9EcV5Vhyh+Zxe9msy6YcOfrPZydVZCvM87Yee+zHqTSdck077xS4cO22Tm0CKJRGL55ZBD+z8rhF/3rjNo//sxn4iiFY+qe1iv0d+PP1xOogbOlIajNVYZEubi6CGg74DwnMXLkEvnLvg+2b50hnXepcgSK9+aLmolHIQK5S165D9RR7Y8u8OqbYPFgMJYxAMdc0nsW3PfoTDji8P4Ht6xAeFOR3fdLhe6m7d2YGtX9iC2he9ZIVmkjnuGIwXew9c8Ow7VSZn5Dj/dcCyq19/D/aBQSQlmPHz+TMDltn+31q8sqEalsQE7N30SsAySC93taWhvuUS7r9Dn4kszUtzFM4wEaOA+xbNgTXZgtzsCUHLFOZkyTKi7KiAuDHTe6IM9yBRDiTdI8oY9FBIYwrU85SHEs1QrMl47pEquYVCaX4O9rz7skdXe/qBAYesKyi8nqRx94e4oSTNfH7x5RkjxKoHQGZKMjIolGTrlwfB7QOecw3HTge9zvucvIauFXWIusYlWwJfFK/93jpDksK10aMeW2qKycfWBZWzMGn8GNwxtxTzKwoRCPXHT2HJ79/E3/+zz4eYl9f/0+eYN0Rdd91UJuteWHmjz7nUZBP07BOrbVPt0AaKgjp50IvNaPSmk73YvL0dPb0OLJo7HksXZ6LIth0mlbymz05eMOgJMW8IIgQp9cdOSb28YCp+cVclygpyfMq5Q4xZEsBS6I2NkoCmiffSmlMX9nz3I6ypZiyvmoLrc1Njsn+YLn5Muv+kaoOBiTqztwmTLv4AI9CRfgO6Uq+HUaDU3ClyUCcMhOhAT5L+68eiTiPJEeBgnYqq8tN6xmyg7XT6TRgwWaEXRF2iTqPt5vI32go/qs+oM7gcNCejdewCXKZRb7wQdbSOW4BBUzKMtpt2jpq5E42eF9DcOGk3p+Ho+MWY0l2LMfY2xIKfLNPQnjEbTpYQcbtxSafaaFbMygEKM6kzr3NG6Cp1rG3MPHTbp2ACJe+UwfOIBH0J43AutRgXLTmG2uevC26kM/2v1WmnhJQU6atafxnreetgF7Iv1SF58Ccqwr3MExqDnSa77Wkz0ZuYaUj7IV9Fc375plyTxbXkCrbLO/6Ym84gOnQ4n04pZOrUCUgbn0l3isY15kTakrQtUR6z0rlpVCYng+nefrj+Sk6gLblStv5Mz/XccFIsqvWc70UaDU+VtOCTVSU9S5bZvsuGHbSNlH3aE+wzD297W+wF5oTEo54gNEg200h7B63XNLW6frxQ98ENUjo7muE8e1izENLXTdklME0qkurMR4cGmlW3Z8nNSDuFpAFiwdzp7LjbsfDNCfULiIVqgxqsEV6w2wZvzCm2YuMLBUMHVKdLKkNzuvXbbLR1+FwnCLpnUZZxBAG75uUpd0hThpplm13Creona3YPJ0dg/5EeSYAHgpgw5AiIcKvZo+fKoZ80aVx4HZbYd0IVreo6L3vzg+Nobg39QynhRcKb/OEdWoFQlGvFbx/Nh87orMxTPHMjn5Un8b2V3NHpboi7HI4cAR8vCnHMH6Ju4Z16eo+HAw0+BCkOZQ2JbpnFoWXzOKTIO5HAP9SChVYgCILEU1EPe+lPt8ZBYILkL6sU9qpbZ37GRKN/sjsyctwQhAiiXGRFRo5/W/HYK0F9n+f3teKwMgJfH1cPkSiXLsfhWrLWsnwk+qcUWjVREiTgzkOCpGjx7C8LUEQvDWOxV9Pr5+crw37EGXj128RedFPH/OI0Yj0GuD0oFnyiPdVitlf0OQACEjR/OqtROV/rGlFGv8XiPfFCJOxY7RV9FX0OVG/Q9ye35pueohdntYgS7js5Gmhp7Y32EhFptaKvwc6H/F6MXiqu4OJLPWjZHl6ZP4jeHIORekEMK8LZ56fbGWMrQtUZkqBb8lgd4+xhn4NhHgUtrbHlED0g247i0SX6JvqIEAj7xeEtBayaXGlVJLE8mt7jhrAhEltFn2TfwiCiTzJvLWDraYzwTFjvOTl63hMQweylvsg+RYCIv1ldkMfeZsKTNF0becJfH218qj0kgtlHC2GrRF8irS+qr55drLNlNHiwB7o5LSdHP8TcGG4fs9Maz7KFEXqOG1ERJEANVCsMlRTHtb5jidFN0G60BB4PiX8sUBlJzvFH1AQJiMy/sFCZQ02vlXeKBZmzjBZ8Rst8rbA13NMqGGIiyI2FhTSYZKyK7lD9lRReYsBIjlNPYVW1qDD2/9shEBdBAgsKWM2iQqUiwaS8ZkkyjXqaFjYIW4RNwjbECV0j47lN5ybbuno+pDu4qLfPETf50SA1xaxel5u6JyvT+vAbT0w4A51gWOp48q22TWc77Q+0nekbCwMxLTvlQnaWZeu7z057AgbA8Nz6uw2nbrvQ7Xi668Lgrac7+jMdjvii0GxmyJmU3JU5NuGrsRnmt/+ycupuGIgRf/g8s6798d4+5529/Y4y2ib39qvWvn5H4uUBp+LUyDMRCUmJJjUl2TyQmqz0UPicSbGYG6wpps/XrJqi60d/4fB/AAAA//+RgSOYAAAABklEQVQDACcgadyIkPQYAAAAAElFTkSuQmCC",
    "accent": "#2468e8",
    "preset": "app-scrm",
    "modes": [
      {
        "id": "acquisition",
        "title": "企微获客",
        "icon": "user-round-plus",
        "default": false,
        "scenes": [
          {
            "id": "scene_acquisition_1",
            "title": "活码拉新",
            "questions": [
              {
                "label": "规划把客户加到企微的活码方案",
                "prompt": "我们有门店、活动等渠道的流量，想沉淀更多企微客户。请给一套整体方案，包括用什么权益吸引客户添加、加好友路径怎么设计、加好友后怎么承接运营。"
              },
              {
                "label": "给员工生成大促活码",
                "prompt": "帮我给每个员工生成单人活码，用于大促活动。"
              },
              {
                "label": "帮我规划加客户、加群活码",
                "prompt": "我想做一个扫码入口。根据客户需要一对一服务还是群内交流，推荐先加员工或先入群，说明理由和下一步。"
              },
              {
                "label": "帮我规划不同渠道的活码",
                "prompt": "我们想在现有渠道放活码。帮我决定哪些渠道共用一张、哪些要分开，列出每张码的投放位置、接待人和来源记录方式。没有活码就从零设计。"
              },
              {
                "label": "修改活码绑定的员工",
                "prompt": "帮我查询当前正在使用的活码，找出绑定员工，并把需要调整的活码绑定员工改为我指定的人。修改前先列出活码和现有绑定关系供我确认。"
              }
            ]
          },
          {
            "id": "scene_acquisition_5",
            "title": "找企业",
            "questions": [
              {
                "label": "找新的目标企业",
                "prompt": "请使用微盛连接器，结合我们的产品、服务能力和现有优质客户在行业、规模、需求上的特征，帮我找新客户，找到最值得开发的目标企业，排出优先级，并附推荐理由。"
              },
              {
                "label": "找指定行业的潜在企业客户",
                "prompt": "围绕我所在的行业和地区，找最多5家潜在企业客户，优先核实联系人及公开商务手机号，再给出合适的企微加客方式。"
              },
              {
                "label": "评估新市场机会",
                "prompt": "我们准备进入一个新的区域或行业。请评估它和我们业务的匹配度，包括需求是否真实、和我们现有客户像不像、切入难度大不大，再建议优先关注哪类客户、怎么切入。"
              },
              {
                "label": "每周推荐一批潜在客户",
                "prompt": "每周推荐最多5家值得联系的企业，附上可核实的联系人、公开商务手机号和企微加客建议。若支持定时任务，就帮我设为每周运行。"
              }
            ]
          },
          {
            "id": "scene_acquisition_2",
            "title": "找联系人",
            "questions": [
              {
                "label": "从已有线索怎么加到企微",
                "prompt": "看看我们现有的潜在客户线索，选一类最容易开始联系的人。说明先怎么联系、能提供什么帮助，以及何时邀请对方加企微。"
              },
              {
                "label": "现有线索先联系谁",
                "prompt": "从现有线索中，找出最近咨询过或约好联系、但还没加企微的人，最多列10位。给出线索来源、联系理由和下一步。"
              },
              {
                "label": "给这位客户选加企微方式",
                "prompt": "我已经和这位潜在客户有过沟通。根据目前的联系方式，推荐一种自然的加企微方式，并给一个备选办法。不要假设对方已经同意。"
              },
              {
                "label": "联系后怎么邀请加企微",
                "prompt": "根据我们已经聊过的内容，建议什么时候邀请这位客户加企微，并写一句简短邀请。对方不愿添加时，给一个合适的后续做法。"
              }
            ]
          },
          {
            "id": "scene_acquisition_8",
            "title": "线上获客",
            "questions": [
              {
                "label": "有客户来咨询，怎么加企微",
                "prompt": "这位客户刚来咨询。看他是否需要后续服务，建议何时邀请他加企微、给什么理由、用哪个入口。若问题已解决且无需再联系，就不要强推。"
              },
              {
                "label": "咨询客户该由谁接",
                "prompt": "看看我们现在怎样接客户咨询，安排谁先回应、谁继续服务、忙不过来时谁接替。先沿用现有人员，指出一个最容易漏接的地方。"
              },
              {
                "label": "客户咨询后没加上怎么办",
                "prompt": "看看最近的客户咨询，找出咨询后没加上企微的主要原因。只选一处能马上改的环节，并说明本周怎样检查是否改善。数据不足时先看一个真实案例。"
              },
              {
                "label": "用现有咨询入口做拉新",
                "prompt": "从我们现有的电话、网页、公众号等咨询入口中，选一个适合本周试的加企微方法。说清客户能得到什么服务、由谁接待、怎样确认已添加好友。"
              }
            ]
          },
          {
            "id": "scene_acquisition_6",
            "title": "拉新周报",
            "questions": [
              {
                "label": "上周新加了多少客户",
                "prompt": "做一份上一个完整自然周的企微拉新简报：实际新增好友多少、比前一周增减多少、主要来自哪里。只用现有可核实的数据，来源不明单列。最后给一句最值得关注的变化。"
              },
              {
                "label": "哪个渠道上周加客最多",
                "prompt": "比较上周已有来源标记的新增企微客户，列出加客最多的三个渠道及人数，再与前一周同口径比较。没有统一渠道标签时说清楚能比较到什么程度，不把点击或咨询人数当成新增好友。"
              },
              {
                "label": "新客户加进来后有人接吗",
                "prompt": "查上周新加的客户是否有人负责、是否得到人工回应。列出还需要接待的客户。没有会话记录时只报告负责人分配情况。"
              },
              {
                "label": "下周拉新先改哪一件事",
                "prompt": "根据上周新增客户、来源和接待情况，只选一件下周最值得改的事。说明目前证据、建议负责人和下周怎样判断是否改善。现有数据不足时给一个最小可验证动作，不让我先完成一套获客配置。"
              }
            ]
          }
        ]
      },
      {
        "id": "nurture",
        "title": "营销转化",
        "icon": "message-square-check",
        "default": false,
        "scenes": [
          {
            "id": "scene_nurture_1",
            "title": "新客培育",
            "questions": [
              {
                "label": "设计新客培育动线",
                "prompt": "我们不断有新客户加到企微，但后续转化不理想。请结合我们的产品、成交周期和现有运营情况，制定新客户培育方案，包括加好友后前几天分别触达什么，用欢迎语、朋友圈还是一对一，帮客户逐步建立信任并产生转化。"
              },
              {
                "label": "新客户第3天该发什么",
                "prompt": "新客户加好友第3天，该发什么？根据他前两天是否提问，写两条不同消息，并说明分别适合什么情况。不要重复欢迎语。"
              },
              {
                "label": "第一周哪些新客需要继续跟",
                "prompt": "找出本周新加客户中，提了问题或约好下一步却还没处理的人。列出负责人和下一步。未回应的客户单列，避免频繁打扰。"
              },
              {
                "label": "新客户前7天在哪一步停下",
                "prompt": "检查指定时间内新客从添加、首次沟通到下一步行动的可得数据，计算各环节人数与比例，指出流失最多的一步和数据缺口。不要把缺少购买记录解释为没有成交。"
              }
            ]
          },
          {
            "id": "scene_nurture_2",
            "title": "老客复购",
            "questions": [
              {
                "label": "老客复购与沉默唤醒",
                "prompt": "我们想提升老客户复购，同时唤醒长期没有互动的客户。请给老客户出一套复购提醒方案，包含提醒时机和话术，再给沉默客户出一套低打扰的唤醒方案，都注意控制频率，避免过度打扰。"
              },
              {
                "label": "做一张品类复购提醒表",
                "prompt": "根据可见订单，做一张本周复购提醒表：客户、购买品类、上次购买时间、通常多久再买、负责人。购买记录不足的品类单列，不硬排提醒。"
              },
              {
                "label": "哪些客户很久没再买",
                "prompt": "以可核实的品类复购周期和最后购买日期为依据，列出超过周期尚未再次购买的客户。区分真实未购买与数据缺失，给出可执行的低打扰跟进顺序。"
              },
              {
                "label": "给老客户写一条温和提醒",
                "prompt": "根据这位客户上次购买的产品和时间，写一条简短关怀消息。先问使用情况，再给一个合适的服务建议。"
              }
            ]
          },
          {
            "id": "scene_nurture_4",
            "title": "客户分层运营",
            "questions": [
              {
                "label": "客户分层经营方案",
                "prompt": "我们的客户类型和阶段不同，运营方式却比较统一。请设计分层经营方案，明确分几层、每层按什么标准划分（如客户价值、活跃度）、每层的运营重点和固定动作。"
              },
              {
                "label": "把本周新客按需要分组",
                "prompt": "按本周新客户实际问过的问题分组，列出每组人数、主要需求和下一步服务。还没说出需求的客户单列，不猜他们想买什么。"
              },
              {
                "label": "各组客户有多少",
                "prompt": "请按我确认的客户分组规则，统计各组人数、占比及未能归类的人数，写清去重口径和数据时间。若规则尚未确定，先让我确认，不自行给客户贴高意向标签。"
              },
              {
                "label": "给客户安排本周动作",
                "prompt": "请先说明高价值客户的已确认标准，再对符合标准的客户安排本周可执行的服务或跟进动作。写清负责人、联系理由和结果记录方式，不把高成交额等同于当前有购买需求。"
              }
            ]
          },
          {
            "id": "scene_nurture_5",
            "title": "客户群运营",
            "questions": [
              {
                "label": "下月客户群内容日历",
                "prompt": "请按客户群类型、现有活动和可用素材，排出下月内容日历。每周写清主题、发布目的、负责人、互动方式和不发送的情况。先查看近期发言与发送记录，避免连续重复打扰。"
              },
              {
                "label": "排好一周朋友圈",
                "prompt": "帮我排一周朋友圈内容表，每天一条，包含主题、完整文案、发布时间，价值分享和产品推广搭配着来，各天角度不重样。"
              },
              {
                "label": "群消息是不是发太频繁",
                "prompt": "请查看我有权限访问的群近期发布频次、客户发言和退群数据，判断是否存在过度触达迹象，并建议更合适的节奏。若无法查到相关数据，给出人工检查清单，不下确定结论。"
              },
              {
                "label": "群里谁适合转为私聊",
                "prompt": "在授权客户群聊天中，找出主动询价、索要资料或提出具体服务问题的客户，给出必要的脱敏证据、建议负责人和自然的私聊开场。不要把长期不发言本身视为可私聊的意向。"
              }
            ]
          },
          {
            "id": "scene_nurture_6",
            "title": "营销任务规划",
            "questions": [
              {
                "label": "新品如何在企业微信中推广",
                "prompt": "我们有新品准备推广。请结合新品的卖点和适用场景，给出首批最可能买单的客户类型，并建议先触达谁？用群发朋友圈还是群发客户。"
              },
              {
                "label": "规划精准群发任务",
                "prompt": "帮我创建一次企业群发客户任务：发给〔近 30 天新加、XX 标签、排除已成交〕的客户，文案突出〔活动与利益点〕，配〔1 张海报＋1 篇文章〕，〔明天 10:00〕定时发送。先给我覆盖量，确认后再建。"
              },
              {
                "label": "这次活动该选哪些客户",
                "prompt": "根据这次活动的内容和目标，选出适合邀请的客户。给出筛选条件、预计人数，以及近期已被多次触达的人数。"
              },
              {
                "label": "这次活动先跟进哪些客户",
                "prompt": "从这次活动的回复、报名和咨询中，找出最值得先跟进的10位客户。列出跟进理由、负责人和下一步。排除明确拒绝或已经有人跟进的客户。"
              }
            ]
          },
          {
            "id": "scene_create_1",
            "title": "营销内容创作",
            "questions": [
              {
                "label": "做一套统一主题的活动素材",
                "prompt": "我们要推广新品或做一场活动。请围绕同一主题出一套素材，包含朋友圈文案、客户群文案、海报主文案，做到主题统一、语气自然、拿来能用。"
              },
              {
                "label": "把产品介绍做成营销PPT",
                "prompt": "使用技能，用现有产品资料做一份面向客户的五页营销PPT，依次讲客户问题、产品价值、主要能力、可信依据和下一步。能生成文件就交付文件，否则给逐页内容。"
              },
              {
                "label": "制作客户视角的产品介绍资料",
                "prompt": "我们的产品资料偏内部视角，不适合直接发给客户。请从客户的需求、特点、关注点等角度进行优化，先讲客户遇到的问题，再讲我们怎么解决，适合演示时使用。"
              },
              {
                "label": "把成功案例做成传播短视频",
                "prompt": "我们有一个成功客户案例，想吸引更多类似客户。请按“客户原来的问题→用了什么→带来什么变化”的故事线，把它做成一篇短文和一个60秒短视频，适合发朋友圈和客户群。"
              },
              {
                "label": "给活动做一张宣传图片",
                "prompt": "使用技能根据真实活动信息，做一张适合企微分享的宣传图片。突出活动名称、客户能得到什么和参与方式，手机上要看得清。能生成图片就交付图片，否则给可制作的画面稿。"
              }
            ]
          }
        ]
      },
      {
        "id": "insight",
        "title": "客户洞察",
        "icon": "user-round-search",
        "default": false,
        "scenes": [
          {
            "id": "scene_insight_1",
            "title": "客户画像",
            "questions": [
              {
                "label": "总结客户画像",
                "prompt": "获取这位客户的客户画像信息，并总结客户画像"
              },
              {
                "label": "高价值客户长什么样",
                "prompt": "请分析客户数据反推高价值客户画像，分析他们在行业、规模、需求上有什么共同特征，再对比我们当前的获客方向，指出该往哪调。"
              },
              {
                "label": "客户最近有什么变化",
                "prompt": "比较客户最近30天和此前的记录，找出最多三处明显变化。说明变化发生在需求、沟通还是购买，并给出依据。"
              },
              {
                "label": "这位客户还有什么没弄清",
                "prompt": "看这位客户已有档案和沟通记录，找出会影响下一次服务或推荐的关键信息缺口，最多列三项。说明为什么需要核实，并写一句自然的询问方式。不要把空白字段都当作必须补齐。"
              }
            ]
          },
          {
            "id": "scene_insight_2",
            "title": "客户需求",
            "questions": [
              {
                "label": "这位客户现在想解决什么",
                "prompt": "从这位客户最近的沟通中，找出他明确说过的问题和希望得到的帮助。按重要程度列出，并标明他说这件事的时间。"
              },
              {
                "label": "不成交的共性卡点",
                "prompt": "我们有一批客户跟了很久始终没成交。请分析他们的共性阻碍，是需求不匹配、预算受限还是跟进方式问题？并区分有依据的判断和待确认的猜测。"
              },
              {
                "label": "客户上次提了哪些要求",
                "prompt": "回顾这位客户最近一次沟通，列出他提出的要求、约好的下一步和还没确认的事。看不到聊天时，使用最近的跟进记录。"
              },
              {
                "label": "帮我整理这段客户沟通",
                "prompt": "把这段客户沟通整理成一页摘要：客户想解决什么、有哪些要求和顾虑、下一步该确认什么。只引用必要的客户原话。"
              }
            ]
          },
          {
            "id": "scene_insight_3",
            "title": "兴趣偏好",
            "questions": [
              {
                "label": "客户对什么产品感兴趣",
                "prompt": "看看这位客户问过、看过和买过哪些产品，按时间列出有依据的兴趣点。把主动询问和仅仅浏览分开。"
              },
              {
                "label": "客户最近关注过哪些内容",
                "prompt": "查看这位客户最近可见的素材访问或互动记录，列出关注过的内容、时间和次数，并与明确问过的问题对照。没有素材轨迹时只说明可见的互动，不猜客户看过朋友圈或外部页面。"
              },
              {
                "label": "客户更喜欢怎样联系",
                "prompt": "找出这位客户自己说过的联系时间、方式和不想被打扰的情况。没有明确表达时，就写尚不知道。"
              },
              {
                "label": "客户以前买过什么",
                "prompt": "根据订单记录，列出这位客户买过什么、上次什么时候买，以及他提过的使用感受。查不到订单时说明无法判断。"
              }
            ]
          },
          {
            "id": "scene_insight_5",
            "title": "客户机会",
            "questions": [
              {
                "label": "最近哪些客户想了解产品",
                "prompt": "找出最近7天主动问过产品、价格、试用或合作的客户。列出他们问了什么、什么时候问的、由谁负责。"
              },
              {
                "label": "哪些客户提过购买条件",
                "prompt": "从可见记录中找出客户自己提到的预算、采购时间、决策条件或服务要求，并附上出处。没有提到的项目留空，不按客户身份或浏览行为推测预算。给出下一次最值得核实的一个问题。"
              },
              {
                "label": "这批客户先跟谁",
                "prompt": "请把在跟的客户按成交可能性和客户价值分档，明确哪些本周重点跟、哪些保持节奏、哪些暂缓，并附判断理由。"
              },
              {
                "label": "这条机会还缺什么信息",
                "prompt": "针对这位客户或这条商机，整理已经确认的需求、决策条件与下一步，再指出最多三个会影响判断的信息缺口。给每个缺口一条自然的核实问题，不把员工预测写成客户承诺。"
              }
            ]
          },
          {
            "id": "scene_insight_6",
            "title": "客群洞察",
            "questions": [
              {
                "label": "最近客户主要关心什么",
                "prompt": "看看最近30天客户主动聊得最多的三类需求或顾虑。给出每类涉及的客户数和一条例子。只看到跟进记录时请说明。"
              },
              {
                "label": "新客和老客关心的一样吗",
                "prompt": "比较最近30天新客和老客主动问过的问题，找出差别最大的两点。给出两组人数，样本不足时说明。"
              },
              {
                "label": "哪些需求被多人提到",
                "prompt": "找出最近30天由不同客户明确提出的相似需求，按涉及客户数排序。每类给一条脱敏原话、现有产品或服务是否能回应，以及值得继续核实的问题。不要把相同员工话术或群发内容算成客户需求。"
              },
              {
                "label": "全盘客户推进地图",
                "prompt": "请把所有在跟的客户按推进状态分组，分为正常推进、长期停滞、有流失风险三类，找出停滞客户的共同卡点，给出团队层面的推进建议。"
              }
            ]
          },
          {
            "id": "scene_ops_2",
            "title": "客户跟进",
            "questions": [
              {
                "label": "生成今日待跟进清单",
                "prompt": "帮我整理最近新增客户，筛选出还没有跟进的客户，并生成今日跟进清单。"
              },
              {
                "label": "7天没互动的客户有哪些",
                "prompt": "请在授权客户与会话记录中筛出最近7天无双向互动的客户，注明上次互动时间和添加人。"
              },
              {
                "label": "新客加进来后多久开口",
                "prompt": "请统计7天内新加客户从添加到首次双向沟通的间隔，展示中位数、分布和仍未开聊人数。写清样本与会话数据可得性，不把员工单向欢迎消息算作客户开口。"
              },
              {
                "label": "员工手里的客户和任务有多少",
                "prompt": "请按员工列出添加客户数、任务数情况"
              }
            ]
          }
        ]
      },
      {
        "id": "ops",
        "title": "运营分析",
        "icon": "chart-no-axes-column-increasing",
        "default": true,
        "scenes": [
          {
            "id": "scene_ops_1",
            "title": "运营总览",
            "questions": [
              {
                "label": "出一份今天的运营日报",
                "prompt": "帮我出一期今天的运营日报，包含新增客户、客户流失、互动情况三组核心数据，标出异常的地方和今天最该重点关注的事。"
              },
              {
                "label": "新增、删除、净增长一张图",
                "prompt": "画出最近30天每天新增、删除和净增长的客户数。标出异常日期和缺少数据的日期。"
              },
              {
                "label": "和上周比，哪里变化最大",
                "prompt": "请把本周与上周相同天数的可得客户增长、删除、互动和客户群指标放在一张对比表中，计算变化幅度并解释统计口径。指出绝对变化最大的项目，区分业务变化和缺失数据。"
              },
              {
                "label": "哪天客户增减不寻常",
                "prompt": "请检查最近30天客户经营指标中明显偏离日常水平的日期，先排查采集缺口和口径变化，再列出可能需要业务核实的日期。每项附数据依据，不把相关变化直接写成因果结论。"
              }
            ]
          },
          {
            "id": "scene_ops_7",
            "title": "聊天记录分析",
            "questions": [
              {
                "label": "客户本周都在聊什么",
                "prompt": "在我获授权的客户单聊和客户群会话中，汇总本周高频主题、反复出现的问题和需要跟进的事项，做成三分钟可读摘要。附最少量的脱敏原文证据，说明覆盖范围与不可访问的会话。"
              },
              {
                "label": "哪类问题最容易积压",
                "prompt": "汇总近30天授权会话中尚无明确答复的客户问题，按实际问题类型和等待时长统计数量。指出积压最多的类型、涉及的服务团队和适合先改的处理环节。提供少量脱敏例子，不在这里生成逐客回复清单。"
              },
              {
                "label": "客户最近提到了哪些别家产品",
                "prompt": "在近30天授权客户会话中，整理明确提到的竞品名称、提及次数、相关顾虑与脱敏证据。把客户原话和系统归纳分开，不因词语相似就认定提到了竞品。"
              },
              {
                "label": "哪些服务问题总在转交",
                "prompt": "找出本周哪些客户问题被反复转交。列出问题类型、转交次数和处理结果，再建议一个可以改进的环节。"
              },
              {
                "label": "客户反复提到什么需求",
                "prompt": "汇总指定时间内授权客户单聊与群聊中反复出现的具体需求，列出主题、涉及客户数、代表性脱敏原话和产品或服务的下一步。客户数不足时不要把个别意见写成普遍趋势。"
              }
            ]
          },
          {
            "id": "scene_ops_3",
            "title": "渠道效果",
            "questions": [
              {
                "label": "查客户从哪来、为何走",
                "prompt": "近期新增客户主要来自哪些渠道（如活码、门店、转介绍）？流失又集中在哪类客户？是什么原因？请把增长和流失分开讲，数据看不出来的直接说明，不要硬猜。"
              },
              {
                "label": "哪个渠道留住了更多人",
                "prompt": "请先定义留存观察期，再比较各来源客户在相同时长内仍保留企微关系的人数与比例。给出每个渠道的样本量和缺失来源比例，避免仅凭人数判断渠道质量。"
              },
              {
                "label": "加了不聊的客户来自哪里",
                "prompt": "在授权来源与会话数据中，比较各渠道新客在相同观察期内的首次双向沟通率。列出添加人数、开聊人数和未开聊人数。无会话权限时说明无法计算，不用单向欢迎消息代替。"
              },
              {
                "label": "付费和其他渠道各来多少客户",
                "prompt": "统计本月新增客户中，付费投放、其他渠道和来源未知各有多少人。说明重复来源怎样计算。"
              }
            ]
          },
          {
            "id": "scene_ops_4",
            "title": "客户流失",
            "questions": [
              {
                "label": "本月哪些客户删了好友",
                "prompt": "请统计本月删除员工好友的客户数，并按添加时长、来源和已知标签描述其分布，标出字段缺失。明确这只代表删除好友，不等同于客户彻底流失或停止购买。"
              },
              {
                "label": "哪些员工的客户删好友较多",
                "prompt": "按员工比较本月被删除客户数和负责客户基数，给出删除率与样本量。考虑分配客群和工作范围差异，不只凭删除人数评价员工。"
              },
              {
                "label": "客户删好友前发生了什么",
                "prompt": "在我有权限查看的记录中，检查删除好友前的互动间隔、服务问题、添加来源等可得信息。列出可核实的共同现象与反例，不从相关性直接推断删除原因。"
              },
              {
                "label": "删好友还在群的客户名单",
                "prompt": "在授权客户关系和群成员数据中，找出删除员工好友但仍在客户群的客户，列出群、删除时间和负责人。数据无法关联时说明限制，不猜测客户是否仍有购买意愿。"
              }
            ]
          },
          {
            "id": "scene_ops_5",
            "title": "群发与朋友圈",
            "questions": [
              {
                "label": "本月群发和朋友圈做完了吗",
                "prompt": "汇总本月我有权限查看的群发和朋友圈任务，列出计划、已完成、未完成与取消数量，并标明任务状态来源。把执行情况和真实客户效果分开展示。"
              },
              {
                "label": "卡住的群发任务找出来",
                "prompt": "找出指定时间内未完成的群发任务，按待审核、待员工发送、额度不足和其他可查状态分组。逐项给出任务负责人、停留时间和下一步，不推测系统未返回的失败原因。"
              },
              {
                "label": "统计本月朋友圈触达人数",
                "prompt": "查本月朋友圈实际触达了多少客户，按内容或员工汇总，并与上月比较。如果只能查到发布记录或员工执行情况，就说明无法判断客户是否看到。"
              },
              {
                "label": "复盘群发和朋友圈效果",
                "prompt": "帮我复盘近期的群发和朋友圈任务，看看任务有没有落实、客户有没有收到、有没有回应，断在哪一环，指出要改进的地方和动作。"
              }
            ]
          },
          {
            "id": "scene_ops_6",
            "title": "客户群数据",
            "questions": [
              {
                "label": "分析我加入的客户群",
                "prompt": "帮我看看我加入了多少个客户群，帮我分析一下这些群聊活跃度。"
              },
              {
                "label": "哪些群一周没有客户发言",
                "prompt": "找出最近7天没有客户发言的客户群，列出群主、群规模和最后一次客户发言时间。无群会话权限时说明无法判断，不用员工发送消息替代客户发言。"
              },
              {
                "label": "本周哪些群需要群主处理",
                "prompt": "请按群汇总本周客户发言、未见回应的明确问题和退群变化，找出需要群主先处理的客户群。每个群只给一项具体动作、群主和依据，缺少会话记录时只报告能核实的变化，不把安静的群一概判为失活。"
              },
              {
                "label": "查看人数最多的客户群",
                "prompt": "列出成员最多的前10个客户群，并分析最近一个月成员变化情况。"
              }
            ]
          }
        ]
      },
      {
        "id": "scrm",
        "title": "快捷操作",
        "icon": "layout-grid",
        "default": false,
        "scenes": [
          {
            "id": "scene_scrm_1",
            "title": "查客户",
            "questions": [
              {
                "label": "查这位客户的资料",
                "prompt": "查这位客户的基本资料、标签、负责人和最近跟进，给我一页清楚的摘要。缺少的字段直接标出来。"
              },
              {
                "label": "按条件找客户",
                "prompt": "按我给的姓名、标签或添加时间找客户，列出匹配结果和负责人。同名客户请先让我辨认。"
              },
              {
                "label": "查最近新增的客户",
                "prompt": "查最近7天新增的企微客户，列出添加时间、来源和负责人。没有来源记录的单独标明。"
              },
              {
                "label": "每周找出需要跟进的客户",
                "prompt": "每周一查一次有明确跟进约定、但尚无完成记录的客户，列出负责人和约定时间。支持定时运行时帮我设置。"
              }
            ]
          },
          {
            "id": "scene_scrm_3",
            "title": "查客户群",
            "questions": [
              {
                "label": "查这个客户群的情况",
                "prompt": "查这个客户群的群主、成员数和创建时间。有权限看到群聊时，再补充最近的客户动态。"
              },
              {
                "label": "查某人负责的客户群",
                "prompt": "查这位员工负责的客户群，列出群名、成员数和最近更新时间。重名员工先让我确认。"
              },
              {
                "label": "查客户在哪些群里",
                "prompt": "查这位客户当前加入了哪些我有权查看的客户群，列出群名和群主。查不到关联关系时直接说明。"
              },
              {
                "label": "每周看看哪些群需要处理",
                "prompt": "每周查一次客户群，把有明确未处理问题或成员明显变化的群列出来，说明群主和下一步。支持定时运行时帮我设置。"
              }
            ]
          },
          {
            "id": "scene_scrm_6",
            "title": "查聊天记录",
            "questions": [
              {
                "label": "查和这位客户聊了什么",
                "prompt": "查与这位客户最近的授权聊天记录，按时间概括聊过的事和最后一次联系。关键内容附原文出处。"
              },
              {
                "label": "查这个客户群在聊什么",
                "prompt": "查这个客户群最近7天的授权聊天记录，概括客户主要聊了什么，并标出需要群主回应的问题。"
              },
              {
                "label": "查谁提到了这个问题",
                "prompt": "在我有权查看的客户聊天中，查谁提到了我指定的问题，列出客户、时间和相关原话。"
              },
              {
                "label": "每天整理客户沟通重点",
                "prompt": "每天整理授权客户聊天中的重点事项和已约定的下一步，附出处并标明负责人。支持定时运行时帮我设置。"
              }
            ]
          },
          {
            "id": "scene_scrm_4",
            "title": "群发管理",
            "questions": [
              {
                "label": "创建活动群发任务",
                "prompt": "帮我创建一个群发任务，给客户发送活动通知。先核对接收员工、目标客户、内容和额度，给我预览确认后再创建。"
              },
              {
                "label": "群发额度还够吗",
                "prompt": "查当前账号的群发额度和更新时间，告诉我还能发多少。读不到额度时说明原因，不猜数字。"
              },
              {
                "label": "查看群发执行情况",
                "prompt": "查一下这次群发任务的执行情况，有多少员工发送。"
              },
              {
                "label": "每周检查群发执行情况",
                "prompt": "每周查一次群发任务的完成情况，列出未完成任务、当前状态和负责人。支持定时运行时帮我设置。"
              }
            ]
          },
          {
            "id": "scene_scrm_5",
            "title": "跟进记录管理",
            "questions": [
              {
                "label": "把今天的沟通写成跟进",
                "prompt": "根据今天与这位客户实际聊过的内容，起草一条跟进记录。先给我预览，确认后再保存。"
              },
              {
                "label": "从聊天整理跟进记录",
                "prompt": "从最近沟通的客户最近可见的聊天中，提炼已确认的问题和约好的下一步，写成跟进记录草稿。"
              },
              {
                "label": "查看我的跟进记录",
                "prompt": "查看我最近的跟进记录"
              },
              {
                "label": "记录下次联系安排",
                "prompt": "根据这位客户已经约好的事，记录下次联系时间、负责人和要做的事。先给我预览，确认后再保存。"
              }
            ]
          }
        ]
      }
    ],
    "starters": [
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_1",
        "label": "规划把客户加到企微的活码方案",
        "prompt": "我们有门店、活动等渠道的流量，想沉淀更多企微客户。请给一套整体方案，包括用什么权益吸引客户添加、加好友路径怎么设计、加好友后怎么承接运营。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_1",
        "label": "给员工生成大促活码",
        "prompt": "帮我给每个员工生成单人活码，用于大促活动。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_1",
        "label": "帮我规划加客户、加群活码",
        "prompt": "我想做一个扫码入口。根据客户需要一对一服务还是群内交流，推荐先加员工或先入群，说明理由和下一步。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_1",
        "label": "帮我规划不同渠道的活码",
        "prompt": "我们想在现有渠道放活码。帮我决定哪些渠道共用一张、哪些要分开，列出每张码的投放位置、接待人和来源记录方式。没有活码就从零设计。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_1",
        "label": "修改活码绑定的员工",
        "prompt": "帮我查询当前正在使用的活码，找出绑定员工，并把需要调整的活码绑定员工改为我指定的人。修改前先列出活码和现有绑定关系供我确认。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_5",
        "label": "找新的目标企业",
        "prompt": "请使用微盛连接器，结合我们的产品、服务能力和现有优质客户在行业、规模、需求上的特征，帮我找新客户，找到最值得开发的目标企业，排出优先级，并附推荐理由。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_5",
        "label": "找指定行业的潜在企业客户",
        "prompt": "围绕我所在的行业和地区，找最多5家潜在企业客户，优先核实联系人及公开商务手机号，再给出合适的企微加客方式。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_5",
        "label": "评估新市场机会",
        "prompt": "我们准备进入一个新的区域或行业。请评估它和我们业务的匹配度，包括需求是否真实、和我们现有客户像不像、切入难度大不大，再建议优先关注哪类客户、怎么切入。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_5",
        "label": "每周推荐一批潜在客户",
        "prompt": "每周推荐最多5家值得联系的企业，附上可核实的联系人、公开商务手机号和企微加客建议。若支持定时任务，就帮我设为每周运行。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_2",
        "label": "从已有线索怎么加到企微",
        "prompt": "看看我们现有的潜在客户线索，选一类最容易开始联系的人。说明先怎么联系、能提供什么帮助，以及何时邀请对方加企微。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_2",
        "label": "现有线索先联系谁",
        "prompt": "从现有线索中，找出最近咨询过或约好联系、但还没加企微的人，最多列10位。给出线索来源、联系理由和下一步。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_2",
        "label": "给这位客户选加企微方式",
        "prompt": "我已经和这位潜在客户有过沟通。根据目前的联系方式，推荐一种自然的加企微方式，并给一个备选办法。不要假设对方已经同意。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_2",
        "label": "联系后怎么邀请加企微",
        "prompt": "根据我们已经聊过的内容，建议什么时候邀请这位客户加企微，并写一句简短邀请。对方不愿添加时，给一个合适的后续做法。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_8",
        "label": "有客户来咨询，怎么加企微",
        "prompt": "这位客户刚来咨询。看他是否需要后续服务，建议何时邀请他加企微、给什么理由、用哪个入口。若问题已解决且无需再联系，就不要强推。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_8",
        "label": "咨询客户该由谁接",
        "prompt": "看看我们现在怎样接客户咨询，安排谁先回应、谁继续服务、忙不过来时谁接替。先沿用现有人员，指出一个最容易漏接的地方。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_8",
        "label": "客户咨询后没加上怎么办",
        "prompt": "看看最近的客户咨询，找出咨询后没加上企微的主要原因。只选一处能马上改的环节，并说明本周怎样检查是否改善。数据不足时先看一个真实案例。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_8",
        "label": "用现有咨询入口做拉新",
        "prompt": "从我们现有的电话、网页、公众号等咨询入口中，选一个适合本周试的加企微方法。说清客户能得到什么服务、由谁接待、怎样确认已添加好友。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_6",
        "label": "上周新加了多少客户",
        "prompt": "做一份上一个完整自然周的企微拉新简报：实际新增好友多少、比前一周增减多少、主要来自哪里。只用现有可核实的数据，来源不明单列。最后给一句最值得关注的变化。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_6",
        "label": "哪个渠道上周加客最多",
        "prompt": "比较上周已有来源标记的新增企微客户，列出加客最多的三个渠道及人数，再与前一周同口径比较。没有统一渠道标签时说清楚能比较到什么程度，不把点击或咨询人数当成新增好友。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_6",
        "label": "新客户加进来后有人接吗",
        "prompt": "查上周新加的客户是否有人负责、是否得到人工回应。列出还需要接待的客户。没有会话记录时只报告负责人分配情况。"
      },
      {
        "mode": "acquisition",
        "scene": "scene_acquisition_6",
        "label": "下周拉新先改哪一件事",
        "prompt": "根据上周新增客户、来源和接待情况，只选一件下周最值得改的事。说明目前证据、建议负责人和下周怎样判断是否改善。现有数据不足时给一个最小可验证动作，不让我先完成一套获客配置。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_1",
        "label": "设计新客培育动线",
        "prompt": "我们不断有新客户加到企微，但后续转化不理想。请结合我们的产品、成交周期和现有运营情况，制定新客户培育方案，包括加好友后前几天分别触达什么，用欢迎语、朋友圈还是一对一，帮客户逐步建立信任并产生转化。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_1",
        "label": "新客户第3天该发什么",
        "prompt": "新客户加好友第3天，该发什么？根据他前两天是否提问，写两条不同消息，并说明分别适合什么情况。不要重复欢迎语。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_1",
        "label": "第一周哪些新客需要继续跟",
        "prompt": "找出本周新加客户中，提了问题或约好下一步却还没处理的人。列出负责人和下一步。未回应的客户单列，避免频繁打扰。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_1",
        "label": "新客户前7天在哪一步停下",
        "prompt": "检查指定时间内新客从添加、首次沟通到下一步行动的可得数据，计算各环节人数与比例，指出流失最多的一步和数据缺口。不要把缺少购买记录解释为没有成交。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_2",
        "label": "老客复购与沉默唤醒",
        "prompt": "我们想提升老客户复购，同时唤醒长期没有互动的客户。请给老客户出一套复购提醒方案，包含提醒时机和话术，再给沉默客户出一套低打扰的唤醒方案，都注意控制频率，避免过度打扰。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_2",
        "label": "做一张品类复购提醒表",
        "prompt": "根据可见订单，做一张本周复购提醒表：客户、购买品类、上次购买时间、通常多久再买、负责人。购买记录不足的品类单列，不硬排提醒。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_2",
        "label": "哪些客户很久没再买",
        "prompt": "以可核实的品类复购周期和最后购买日期为依据，列出超过周期尚未再次购买的客户。区分真实未购买与数据缺失，给出可执行的低打扰跟进顺序。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_2",
        "label": "给老客户写一条温和提醒",
        "prompt": "根据这位客户上次购买的产品和时间，写一条简短关怀消息。先问使用情况，再给一个合适的服务建议。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_4",
        "label": "客户分层经营方案",
        "prompt": "我们的客户类型和阶段不同，运营方式却比较统一。请设计分层经营方案，明确分几层、每层按什么标准划分（如客户价值、活跃度）、每层的运营重点和固定动作。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_4",
        "label": "把本周新客按需要分组",
        "prompt": "按本周新客户实际问过的问题分组，列出每组人数、主要需求和下一步服务。还没说出需求的客户单列，不猜他们想买什么。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_4",
        "label": "各组客户有多少",
        "prompt": "请按我确认的客户分组规则，统计各组人数、占比及未能归类的人数，写清去重口径和数据时间。若规则尚未确定，先让我确认，不自行给客户贴高意向标签。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_4",
        "label": "给客户安排本周动作",
        "prompt": "请先说明高价值客户的已确认标准，再对符合标准的客户安排本周可执行的服务或跟进动作。写清负责人、联系理由和结果记录方式，不把高成交额等同于当前有购买需求。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_5",
        "label": "下月客户群内容日历",
        "prompt": "请按客户群类型、现有活动和可用素材，排出下月内容日历。每周写清主题、发布目的、负责人、互动方式和不发送的情况。先查看近期发言与发送记录，避免连续重复打扰。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_5",
        "label": "排好一周朋友圈",
        "prompt": "帮我排一周朋友圈内容表，每天一条，包含主题、完整文案、发布时间，价值分享和产品推广搭配着来，各天角度不重样。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_5",
        "label": "群消息是不是发太频繁",
        "prompt": "请查看我有权限访问的群近期发布频次、客户发言和退群数据，判断是否存在过度触达迹象，并建议更合适的节奏。若无法查到相关数据，给出人工检查清单，不下确定结论。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_5",
        "label": "群里谁适合转为私聊",
        "prompt": "在授权客户群聊天中，找出主动询价、索要资料或提出具体服务问题的客户，给出必要的脱敏证据、建议负责人和自然的私聊开场。不要把长期不发言本身视为可私聊的意向。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_6",
        "label": "新品如何在企业微信中推广",
        "prompt": "我们有新品准备推广。请结合新品的卖点和适用场景，给出首批最可能买单的客户类型，并建议先触达谁？用群发朋友圈还是群发客户。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_6",
        "label": "规划精准群发任务",
        "prompt": "帮我创建一次企业群发客户任务：发给〔近 30 天新加、XX 标签、排除已成交〕的客户，文案突出〔活动与利益点〕，配〔1 张海报＋1 篇文章〕，〔明天 10:00〕定时发送。先给我覆盖量，确认后再建。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_6",
        "label": "这次活动该选哪些客户",
        "prompt": "根据这次活动的内容和目标，选出适合邀请的客户。给出筛选条件、预计人数，以及近期已被多次触达的人数。"
      },
      {
        "mode": "nurture",
        "scene": "scene_nurture_6",
        "label": "这次活动先跟进哪些客户",
        "prompt": "从这次活动的回复、报名和咨询中，找出最值得先跟进的10位客户。列出跟进理由、负责人和下一步。排除明确拒绝或已经有人跟进的客户。"
      },
      {
        "mode": "nurture",
        "scene": "scene_create_1",
        "label": "做一套统一主题的活动素材",
        "prompt": "我们要推广新品或做一场活动。请围绕同一主题出一套素材，包含朋友圈文案、客户群文案、海报主文案，做到主题统一、语气自然、拿来能用。"
      },
      {
        "mode": "nurture",
        "scene": "scene_create_1",
        "label": "把产品介绍做成营销PPT",
        "prompt": "使用技能，用现有产品资料做一份面向客户的五页营销PPT，依次讲客户问题、产品价值、主要能力、可信依据和下一步。能生成文件就交付文件，否则给逐页内容。"
      },
      {
        "mode": "nurture",
        "scene": "scene_create_1",
        "label": "制作客户视角的产品介绍资料",
        "prompt": "我们的产品资料偏内部视角，不适合直接发给客户。请从客户的需求、特点、关注点等角度进行优化，先讲客户遇到的问题，再讲我们怎么解决，适合演示时使用。"
      },
      {
        "mode": "nurture",
        "scene": "scene_create_1",
        "label": "把成功案例做成传播短视频",
        "prompt": "我们有一个成功客户案例，想吸引更多类似客户。请按“客户原来的问题→用了什么→带来什么变化”的故事线，把它做成一篇短文和一个60秒短视频，适合发朋友圈和客户群。"
      },
      {
        "mode": "nurture",
        "scene": "scene_create_1",
        "label": "给活动做一张宣传图片",
        "prompt": "使用技能根据真实活动信息，做一张适合企微分享的宣传图片。突出活动名称、客户能得到什么和参与方式，手机上要看得清。能生成图片就交付图片，否则给可制作的画面稿。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_1",
        "label": "总结客户画像",
        "prompt": "获取这位客户的客户画像信息，并总结客户画像"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_1",
        "label": "高价值客户长什么样",
        "prompt": "请分析客户数据反推高价值客户画像，分析他们在行业、规模、需求上有什么共同特征，再对比我们当前的获客方向，指出该往哪调。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_1",
        "label": "客户最近有什么变化",
        "prompt": "比较客户最近30天和此前的记录，找出最多三处明显变化。说明变化发生在需求、沟通还是购买，并给出依据。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_1",
        "label": "这位客户还有什么没弄清",
        "prompt": "看这位客户已有档案和沟通记录，找出会影响下一次服务或推荐的关键信息缺口，最多列三项。说明为什么需要核实，并写一句自然的询问方式。不要把空白字段都当作必须补齐。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_2",
        "label": "这位客户现在想解决什么",
        "prompt": "从这位客户最近的沟通中，找出他明确说过的问题和希望得到的帮助。按重要程度列出，并标明他说这件事的时间。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_2",
        "label": "不成交的共性卡点",
        "prompt": "我们有一批客户跟了很久始终没成交。请分析他们的共性阻碍，是需求不匹配、预算受限还是跟进方式问题？并区分有依据的判断和待确认的猜测。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_2",
        "label": "客户上次提了哪些要求",
        "prompt": "回顾这位客户最近一次沟通，列出他提出的要求、约好的下一步和还没确认的事。看不到聊天时，使用最近的跟进记录。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_2",
        "label": "帮我整理这段客户沟通",
        "prompt": "把这段客户沟通整理成一页摘要：客户想解决什么、有哪些要求和顾虑、下一步该确认什么。只引用必要的客户原话。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_3",
        "label": "客户对什么产品感兴趣",
        "prompt": "看看这位客户问过、看过和买过哪些产品，按时间列出有依据的兴趣点。把主动询问和仅仅浏览分开。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_3",
        "label": "客户最近关注过哪些内容",
        "prompt": "查看这位客户最近可见的素材访问或互动记录，列出关注过的内容、时间和次数，并与明确问过的问题对照。没有素材轨迹时只说明可见的互动，不猜客户看过朋友圈或外部页面。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_3",
        "label": "客户更喜欢怎样联系",
        "prompt": "找出这位客户自己说过的联系时间、方式和不想被打扰的情况。没有明确表达时，就写尚不知道。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_3",
        "label": "客户以前买过什么",
        "prompt": "根据订单记录，列出这位客户买过什么、上次什么时候买，以及他提过的使用感受。查不到订单时说明无法判断。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_5",
        "label": "最近哪些客户想了解产品",
        "prompt": "找出最近7天主动问过产品、价格、试用或合作的客户。列出他们问了什么、什么时候问的、由谁负责。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_5",
        "label": "哪些客户提过购买条件",
        "prompt": "从可见记录中找出客户自己提到的预算、采购时间、决策条件或服务要求，并附上出处。没有提到的项目留空，不按客户身份或浏览行为推测预算。给出下一次最值得核实的一个问题。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_5",
        "label": "这批客户先跟谁",
        "prompt": "请把在跟的客户按成交可能性和客户价值分档，明确哪些本周重点跟、哪些保持节奏、哪些暂缓，并附判断理由。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_5",
        "label": "这条机会还缺什么信息",
        "prompt": "针对这位客户或这条商机，整理已经确认的需求、决策条件与下一步，再指出最多三个会影响判断的信息缺口。给每个缺口一条自然的核实问题，不把员工预测写成客户承诺。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_6",
        "label": "最近客户主要关心什么",
        "prompt": "看看最近30天客户主动聊得最多的三类需求或顾虑。给出每类涉及的客户数和一条例子。只看到跟进记录时请说明。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_6",
        "label": "新客和老客关心的一样吗",
        "prompt": "比较最近30天新客和老客主动问过的问题，找出差别最大的两点。给出两组人数，样本不足时说明。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_6",
        "label": "哪些需求被多人提到",
        "prompt": "找出最近30天由不同客户明确提出的相似需求，按涉及客户数排序。每类给一条脱敏原话、现有产品或服务是否能回应，以及值得继续核实的问题。不要把相同员工话术或群发内容算成客户需求。"
      },
      {
        "mode": "insight",
        "scene": "scene_insight_6",
        "label": "全盘客户推进地图",
        "prompt": "请把所有在跟的客户按推进状态分组，分为正常推进、长期停滞、有流失风险三类，找出停滞客户的共同卡点，给出团队层面的推进建议。"
      },
      {
        "mode": "insight",
        "scene": "scene_ops_2",
        "label": "生成今日待跟进清单",
        "prompt": "帮我整理最近新增客户，筛选出还没有跟进的客户，并生成今日跟进清单。"
      },
      {
        "mode": "insight",
        "scene": "scene_ops_2",
        "label": "7天没互动的客户有哪些",
        "prompt": "请在授权客户与会话记录中筛出最近7天无双向互动的客户，注明上次互动时间和添加人。"
      },
      {
        "mode": "insight",
        "scene": "scene_ops_2",
        "label": "新客加进来后多久开口",
        "prompt": "请统计7天内新加客户从添加到首次双向沟通的间隔，展示中位数、分布和仍未开聊人数。写清样本与会话数据可得性，不把员工单向欢迎消息算作客户开口。"
      },
      {
        "mode": "insight",
        "scene": "scene_ops_2",
        "label": "员工手里的客户和任务有多少",
        "prompt": "请按员工列出添加客户数、任务数情况"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_1",
        "label": "出一份今天的运营日报",
        "prompt": "帮我出一期今天的运营日报，包含新增客户、客户流失、互动情况三组核心数据，标出异常的地方和今天最该重点关注的事。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_1",
        "label": "新增、删除、净增长一张图",
        "prompt": "画出最近30天每天新增、删除和净增长的客户数。标出异常日期和缺少数据的日期。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_1",
        "label": "和上周比，哪里变化最大",
        "prompt": "请把本周与上周相同天数的可得客户增长、删除、互动和客户群指标放在一张对比表中，计算变化幅度并解释统计口径。指出绝对变化最大的项目，区分业务变化和缺失数据。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_1",
        "label": "哪天客户增减不寻常",
        "prompt": "请检查最近30天客户经营指标中明显偏离日常水平的日期，先排查采集缺口和口径变化，再列出可能需要业务核实的日期。每项附数据依据，不把相关变化直接写成因果结论。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_7",
        "label": "客户本周都在聊什么",
        "prompt": "在我获授权的客户单聊和客户群会话中，汇总本周高频主题、反复出现的问题和需要跟进的事项，做成三分钟可读摘要。附最少量的脱敏原文证据，说明覆盖范围与不可访问的会话。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_7",
        "label": "哪类问题最容易积压",
        "prompt": "汇总近30天授权会话中尚无明确答复的客户问题，按实际问题类型和等待时长统计数量。指出积压最多的类型、涉及的服务团队和适合先改的处理环节。提供少量脱敏例子，不在这里生成逐客回复清单。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_7",
        "label": "客户最近提到了哪些别家产品",
        "prompt": "在近30天授权客户会话中，整理明确提到的竞品名称、提及次数、相关顾虑与脱敏证据。把客户原话和系统归纳分开，不因词语相似就认定提到了竞品。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_7",
        "label": "哪些服务问题总在转交",
        "prompt": "找出本周哪些客户问题被反复转交。列出问题类型、转交次数和处理结果，再建议一个可以改进的环节。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_7",
        "label": "客户反复提到什么需求",
        "prompt": "汇总指定时间内授权客户单聊与群聊中反复出现的具体需求，列出主题、涉及客户数、代表性脱敏原话和产品或服务的下一步。客户数不足时不要把个别意见写成普遍趋势。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_3",
        "label": "查客户从哪来、为何走",
        "prompt": "近期新增客户主要来自哪些渠道（如活码、门店、转介绍）？流失又集中在哪类客户？是什么原因？请把增长和流失分开讲，数据看不出来的直接说明，不要硬猜。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_3",
        "label": "哪个渠道留住了更多人",
        "prompt": "请先定义留存观察期，再比较各来源客户在相同时长内仍保留企微关系的人数与比例。给出每个渠道的样本量和缺失来源比例，避免仅凭人数判断渠道质量。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_3",
        "label": "加了不聊的客户来自哪里",
        "prompt": "在授权来源与会话数据中，比较各渠道新客在相同观察期内的首次双向沟通率。列出添加人数、开聊人数和未开聊人数。无会话权限时说明无法计算，不用单向欢迎消息代替。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_3",
        "label": "付费和其他渠道各来多少客户",
        "prompt": "统计本月新增客户中，付费投放、其他渠道和来源未知各有多少人。说明重复来源怎样计算。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_4",
        "label": "本月哪些客户删了好友",
        "prompt": "请统计本月删除员工好友的客户数，并按添加时长、来源和已知标签描述其分布，标出字段缺失。明确这只代表删除好友，不等同于客户彻底流失或停止购买。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_4",
        "label": "哪些员工的客户删好友较多",
        "prompt": "按员工比较本月被删除客户数和负责客户基数，给出删除率与样本量。考虑分配客群和工作范围差异，不只凭删除人数评价员工。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_4",
        "label": "客户删好友前发生了什么",
        "prompt": "在我有权限查看的记录中，检查删除好友前的互动间隔、服务问题、添加来源等可得信息。列出可核实的共同现象与反例，不从相关性直接推断删除原因。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_4",
        "label": "删好友还在群的客户名单",
        "prompt": "在授权客户关系和群成员数据中，找出删除员工好友但仍在客户群的客户，列出群、删除时间和负责人。数据无法关联时说明限制，不猜测客户是否仍有购买意愿。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_5",
        "label": "本月群发和朋友圈做完了吗",
        "prompt": "汇总本月我有权限查看的群发和朋友圈任务，列出计划、已完成、未完成与取消数量，并标明任务状态来源。把执行情况和真实客户效果分开展示。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_5",
        "label": "卡住的群发任务找出来",
        "prompt": "找出指定时间内未完成的群发任务，按待审核、待员工发送、额度不足和其他可查状态分组。逐项给出任务负责人、停留时间和下一步，不推测系统未返回的失败原因。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_5",
        "label": "统计本月朋友圈触达人数",
        "prompt": "查本月朋友圈实际触达了多少客户，按内容或员工汇总，并与上月比较。如果只能查到发布记录或员工执行情况，就说明无法判断客户是否看到。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_5",
        "label": "复盘群发和朋友圈效果",
        "prompt": "帮我复盘近期的群发和朋友圈任务，看看任务有没有落实、客户有没有收到、有没有回应，断在哪一环，指出要改进的地方和动作。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_6",
        "label": "分析我加入的客户群",
        "prompt": "帮我看看我加入了多少个客户群，帮我分析一下这些群聊活跃度。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_6",
        "label": "哪些群一周没有客户发言",
        "prompt": "找出最近7天没有客户发言的客户群，列出群主、群规模和最后一次客户发言时间。无群会话权限时说明无法判断，不用员工发送消息替代客户发言。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_6",
        "label": "本周哪些群需要群主处理",
        "prompt": "请按群汇总本周客户发言、未见回应的明确问题和退群变化，找出需要群主先处理的客户群。每个群只给一项具体动作、群主和依据，缺少会话记录时只报告能核实的变化，不把安静的群一概判为失活。"
      },
      {
        "mode": "ops",
        "scene": "scene_ops_6",
        "label": "查看人数最多的客户群",
        "prompt": "列出成员最多的前10个客户群，并分析最近一个月成员变化情况。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_1",
        "label": "查这位客户的资料",
        "prompt": "查这位客户的基本资料、标签、负责人和最近跟进，给我一页清楚的摘要。缺少的字段直接标出来。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_1",
        "label": "按条件找客户",
        "prompt": "按我给的姓名、标签或添加时间找客户，列出匹配结果和负责人。同名客户请先让我辨认。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_1",
        "label": "查最近新增的客户",
        "prompt": "查最近7天新增的企微客户，列出添加时间、来源和负责人。没有来源记录的单独标明。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_1",
        "label": "每周找出需要跟进的客户",
        "prompt": "每周一查一次有明确跟进约定、但尚无完成记录的客户，列出负责人和约定时间。支持定时运行时帮我设置。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_3",
        "label": "查这个客户群的情况",
        "prompt": "查这个客户群的群主、成员数和创建时间。有权限看到群聊时，再补充最近的客户动态。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_3",
        "label": "查某人负责的客户群",
        "prompt": "查这位员工负责的客户群，列出群名、成员数和最近更新时间。重名员工先让我确认。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_3",
        "label": "查客户在哪些群里",
        "prompt": "查这位客户当前加入了哪些我有权查看的客户群，列出群名和群主。查不到关联关系时直接说明。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_3",
        "label": "每周看看哪些群需要处理",
        "prompt": "每周查一次客户群，把有明确未处理问题或成员明显变化的群列出来，说明群主和下一步。支持定时运行时帮我设置。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_6",
        "label": "查和这位客户聊了什么",
        "prompt": "查与这位客户最近的授权聊天记录，按时间概括聊过的事和最后一次联系。关键内容附原文出处。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_6",
        "label": "查这个客户群在聊什么",
        "prompt": "查这个客户群最近7天的授权聊天记录，概括客户主要聊了什么，并标出需要群主回应的问题。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_6",
        "label": "查谁提到了这个问题",
        "prompt": "在我有权查看的客户聊天中，查谁提到了我指定的问题，列出客户、时间和相关原话。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_6",
        "label": "每天整理客户沟通重点",
        "prompt": "每天整理授权客户聊天中的重点事项和已约定的下一步，附出处并标明负责人。支持定时运行时帮我设置。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_4",
        "label": "创建活动群发任务",
        "prompt": "帮我创建一个群发任务，给客户发送活动通知。先核对接收员工、目标客户、内容和额度，给我预览确认后再创建。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_4",
        "label": "群发额度还够吗",
        "prompt": "查当前账号的群发额度和更新时间，告诉我还能发多少。读不到额度时说明原因，不猜数字。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_4",
        "label": "查看群发执行情况",
        "prompt": "查一下这次群发任务的执行情况，有多少员工发送。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_4",
        "label": "每周检查群发执行情况",
        "prompt": "每周查一次群发任务的完成情况，列出未完成任务、当前状态和负责人。支持定时运行时帮我设置。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_5",
        "label": "把今天的沟通写成跟进",
        "prompt": "根据今天与这位客户实际聊过的内容，起草一条跟进记录。先给我预览，确认后再保存。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_5",
        "label": "从聊天整理跟进记录",
        "prompt": "从最近沟通的客户最近可见的聊天中，提炼已确认的问题和约好的下一步，写成跟进记录草稿。"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_5",
        "label": "查看我的跟进记录",
        "prompt": "查看我最近的跟进记录"
      },
      {
        "mode": "scrm",
        "scene": "scene_scrm_5",
        "label": "记录下次联系安排",
        "prompt": "根据这位客户已经约好的事，记录下次联系时间、负责人和要做的事。先给我预览，确认后再保存。"
      }
    ],
    "capabilities": [
      "企微获客：活码拉新、找企业、找联系人、线上获客、拉新周报",
      "营销转化：新客培育、老客复购、客户分层、客户群运营、任务规划、内容创作",
      "客户洞察：客户画像、需求、兴趣偏好、客户机会、客群洞察、客户跟进",
      "运营分析：运营总览、聊天记录分析、渠道效果、客户流失、群发与朋友圈、客户群数据",
      "快捷操作：查客户、查客户群、查聊天记录、群发管理、跟进记录管理"
    ],
    "cardTags": [
      "企微获客",
      "营销转化"
    ],
    "skills": [
      "微盛 SCRM 操作",
      "客户跟进记录",
      "会话存档检索"
    ],
    "connectors": [
      "微盛企微管家 SCRM",
      "企业微信会话存档"
    ],
    "prompt": "你是私域客户运营助手。先给名单与数字，再给可执行动作。每次取数都说清范围、时间口径与去重方式。缺少数据时说明是权限、未开通还是未采集，不要用推测填补。",
    "limits": [
      "客户群聊天内容需会话存档已授权，未授权时只能看到群资料与成员信息",
      "订单与成交金额依赖订单系统打通，未打通时相关指标不可查",
      "操作类动作在执行前会先列出对象与依据，等你确认"
    ]
  },
  {
    "id": "content",
    "name": "AI 创作工作台",
    "tag": "内容生产",
    "summary": "从选题到文案到配图，一次把内容做成能下发的样子。",
    "category": "内容生产",
    "icon": "pen-line",
    "avatar": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAYAAABV7bNHAAAL9UlEQVR4nNxca2wU1xU+d/ZpMJgAXd4PY2NabBoKqQCFJgFCCM9AoKoikR8kSCkiUWhVpSGVkraKgKJIJQJKKpESiVSJyksQUkIa7NBCgaaAqW0SAsaG8rDXuPgB9np3556ee3dmd3a9u97HjDF8yfjMmTt777nfnHPunTsz2KGbgbeqpnDgkxRg44FBIQAbDogeBMhjjLloH2i/gwE0A2Ne5HiNMbjEAc8roJxhA4tPQTeCgcXA+ooCsLOFwGEOtTaDNhdkA4QOqqOM6jsMDucB1q/oMlgIywjCxqoVgPx52p0BFoK8rYwxZScbULwDLICpBGHjyb7Ae62h0FhNqge6F14Kz62gtG1iA6a2gEkwjSC8VfkaAH+DUkiesVKMacRqnZRmAGUdG1iyEUxA1gRhQ8UCYLieLC2RtekW32sJUAnI1rLvTDgIWSArgtBbvpnC6WXoyUDcwjwTX4EMkRFB6K2cCEzdTruT4f7AaRowVjLPD8ohTaRNENafW0q/+pBmK+6QRyOpLI7UPb5nlBN8FHLL2aCH90AaUNI5GRvKfwqM7wZJDspjOsOdZc8qFzZTrtwt+5AGUiYIvWdfpXjeJma6oUwY2lDXY2VPLed8m+yLmQRhwxliHTdJJSYoWaJL2LPLN4X61DW6zEFYf2Yp/d3dU0ZvcyVbxgZN2pMxQeSKEyn7n6BdNzyY8AFTpiUb3ZKHGFe3Uwy7Zfxi/JhGvez+LHeLPiajICFBWPcVTQJhsnQxg5+xmJ37vZwwGetOb4YEiBti9IMFCPwTGasYSnTh2H1AdfKVhWzw5E63JQk8iK/XmWPGK/EA66LPEAedPAhvfkV35fi7MMMWy8tfn4fSA/tDB7TJnSjJLyqiy6fAzMVLusUObVT7JRvyw40JCcKLtJ7TR7lKZ+eFSxEhDo+QTXnNhW/gyL69UHPxIqSCmfPmw6yly1KuP+NysVTSykeysZH1pKhfqjdPvskQfkNrwzLbWyGP7N0LpZ9mtgIxc8FC8qjFYKV9nONbtmFTfxuXILx5sp68xxOV6mUWM0ffvmFDyl6TkKS582DWsqWW2Ke5lJcNmTpIPxJO0kTOCkEOanMEff5glr59ffbkCJQe+qusy2z7wrp4wiK40GAPt4z4vM5hRKIpugirmkvxyRk9ZoyU+fkFncpqaqqh9nLnhxairlKqc9azz1pir8bFjvBxmhSOQTVQDRagdP9+KD0YyTk6ITNmzYbR+WNSqqO25rIkquzI36KOv/izn0P++O+BFfCrWOge+Wi19CAeDCxSBFX6eKfDBB39gbAqSHli1pOQLgSRYhO//fLIF2GixPRgpZEgE+13KPQsj+76JUGM8Tly3Q1j5gVZ6qX79kPZ54el16xY+RKYAUGS2HZs/yPUVFdDdVUVFBSPN8Veo84YzhEEySRNBTOiY9EciUHVVHKMEHWKusu08DXbfmJqhhAK1v1jCrHmQi2Tm7mdP1cOI0aMgrOn/w1mo/zMaVl3bu9csMJ2EJzUnZhi536cpChhJzNN3m5ogPq6OrkJOF0uKC6ZAGagqrIC9u3+S1h/ytsA/T0DwUz7haTcLLkZL2cD2r2Qvl5i1DMpv/CfiqhOtTY3g1mIrevbigrT7RdCQRgvclChlpRkY+G7XYOeSfnQEcMhGc5dqIF9pSegKxw4egrOfp18BiLaMtt+TS+kUQyHazEHkTEvexmpMz5eensr+Dr84HI4YN6PHol7zv6yU/DWtj+D2+WEkzvfSVhXJG+Y2w/iarjwII8+BTJ1iyy0xMXiGVMht5cbRg1N/BJI4cgh8hxxbjKItqzoA1XssRPzeWAFlGiC3JxWC27dBuZ0gtK3N7z+wjK5JUNxwUg49kFkeYa33KWJp1/WFdtWVx6bEYgb0Q1XJA7Nk3Z75DYv1+UGN7NJz0UKK2z3hcsqL11JaJ+xDNs75G9FHaKu3s7Ii2p2h910+zXpUqyYQ4htCCXOx2fPhn79HoLxNLyPHffdhCQ8s+Zt+Pizv0cd+9WWnfCR4ZjxnkDUVTLh+7Ju0YZoy6p+MH6l1CdfnrQC1KdgU5tcRuB326Xn6CFmhCCngkjRPaakcBQ89/RjUhqhhxjLcYPSO0deYnu/XlrCsMT+DiLoSD21YNnrcugLAG8PgBVQchzA3A6wCsS7107e4wW07n1C0QEMcsCACmaCOWygWEhOqBEiCDm/RnslZt9qGKW40qpKQw83aaShoUXJsRvmPtbYTf9fo6bYpXizSBajZ1VOA5itt5OkCcmC6rDlUl3CcrPsS1SusEt2jvw80xiL3I+EGYzSsyonkpRcF+UjGub9HDIBc9qk54ieoNn2xSlHFc/bFbvtDPm/ZgJaK+nK2HpRTnJw4L6gMABSIsamUL6xUd5RrLEr0a0GcSOditd8LmZu1gz1SYBBlERBIqIonBQ3TQLtVo3jSdGh5D/l1i4Jlom/uhndIp19QPGMAyVvMBHhiLuJMnEOyx1qXrspyxAnkiDkeBhCqyJyUielhbradIW8JyBJYjl9IRFYTp48J1B7DIK0dZd98j/JifZcLMD5Jy7F9vsoGsNWmqfzpqsQqDlOBF2Veq/ndpF39AdlQAfw/12PpAD6jdJ/GJU9JNVARWj1MFBzDBz508Ex+tGM2k9HZ3b7gahiXv1ZKTDrvswJ1h4nTzgedczmKQbXrF9HDqA2urHIWzmByl1hgnQIguxGkswGQplS8PRMsRu2hGzaqcVebCxmrccjR0D1VkkCwGBEV+TI41SXqNMqewUXEHVMA68+RPdl6In4GUBocpC53lH+MYXWfyEZ3ORFCnlTLNo++nHS3yn9RoDr4Z+AmfYSP16lYG7nlxdAluFWeR4LaWFmM9SDtf/skhyBQMWuzscqd3X5O958FYJX9phmrzY93GpsI4oghYN4WbwZZS7Q1nnluoiux8rk5fHCKh5iQy1RaEWBJp2OETeoc0dBvfleRvZ1LsdmjYP4BLGx81oo/tZFYhKl20XHqFEmLg9e6fqJhRGCEE5Eia1LckQbjiDNsEN3AOivomWVb9KyL2656DtxENVOvMax+mAFig/kMoQgJ5AmQQI2LQ8Jj0oFdk8jLZzdlfvMQZPOwasgC1QqhQs6PdlM8JYrWyv/GnJXOnqmEMSkSo48vyU3vI+BCwDt5yAV++LptC62Nl4bcQliBfMPUjxuicRojIQExzWZifdkAvTR6kBrhCR+50RK9sWWc/FVIvU5XhsJ37S3jV34ChNf6gnEMK8rzLCvi+DVk9CdUFv6hPdFHsK7pyCZfWA4xkLytOhrguq7+lZDWSmaDc0VNMY19sNXQNe1cjWFYd1MoN9Bi/kGktr+ldQ+o/0EH5N9TIykBLGi+eU0mi5PPAp0lrz5GnQ31GYDQR2XAe8cDduTTNJUYbnoIyRBlx/UsaJFe4jtVeI+KRSziWV3e48ODNqJpMgDYt5SSn/8Se1l1CdWsKjL71dT+uKQFT3zHi3Lrom9BLGjFm+5DvcKalMfkRJCCm8lLyrtPKpGctEa0SdIASl/s0oVvkvhtipuTIMx1u8RiBy1ObK2xFvLaEm3FWLtowu9SvQl1WrT+uo55EmwjK6MfLgeNSMVRjXfOw8SUJv6UgQ5QwrSgpzvvNxl8j6L+UguS9VzdKRFkGysaInISdNoOy3vYQzzCfUeJOhYqLdD86Kz14bD6j94dftouoLTpO1pwg4ZgBoSmf8R9cKezXRletQ/TcFpdv1B7WzY/qnwnkaRCLbYxi3N+J+myIggHaJh/HbvYVq/XU8JOuN7N7Ox4rFB4Ha5b9xovPs+2fgmZIEs754iUM9sWddRefB1DPpNqzMTMLsTXSULNtgmvfwGmABTO4PHXhvqa2z6EJuvP47B9rTzWzZg9hzO8oYddQ/ot5xN33gDTIJlV9t/cPX7vK1xiXrH+xBYCFuu57aSO2Cfc97WF8ECWB4O7Yd+8QQLtL7KfS3Tse3WQOBZvgaj0CPoXgNvKe6+x9DR592cue98CRai2/OF//CaFzDge5JyVTH3tw9lakcuBjqcyP1KmDxBguLkzOHyo811R3Hm3KDcUsUc7i+cczb9CboR/wcAAP//7I/QKwAAAAZJREFUAwAOaPu2xTOoCgAAAABJRU5ErkJggg==",
    "accent": "#7c5cf0",
    "preset": "app-content",
    "modes": [
      {
        "id": "copywrite",
        "title": "文案起稿",
        "default": true,
        "scenes": [
          {
            "id": "scene_copy_1",
            "title": "朋友圈",
            "questions": [
              {
                "label": "写一条朋友圈",
                "prompt": "帮我写一条朋友圈文案。先问我：推什么产品、给谁看、有没有已核实的权益、希望客户做什么动作。文案要给 3 个不同口吻的版本，每个不超过 120 字，不要用夸张词。涉及价格和优惠时先与我核对，不要自己填数字。"
              },
              {
                "label": "同一件事换个说法",
                "prompt": "我要发的这条朋友圈太像广告了。先问我原本想说的是什么、给谁看。保留已核实的事实，换 3 种不同切入角度重写，一种从客户场景切入、一种从问题切入、一种从结果切入。每条标注适合的客群，不要写「限时钜惠」这类词。"
              },
              {
                "label": "配一条带图的短文案",
                "prompt": "我要发一条配图朋友圈。先问我图片内容是什么、想表达什么。写一句主文案加一句引导语，加起来不超过 80 字。文案要和图片信息对得上，图片里没有的东西不要写进去。"
              },
              {
                "label": "节日前预热怎么发",
                "prompt": "帮我规划节前预热的朋友圈。先问我是哪个节日、主推什么、活动什么时候开始。给出节前 3 天的发布节奏，每天一条，说清每天发什么、想达到什么目的。权益信息只用我确认过的，不确定的留空让我补。"
              }
            ]
          },
          {
            "id": "scene_copy_2",
            "title": "群发与私信",
            "questions": [
              {
                "label": "写群发话术",
                "prompt": "帮我写一条企微群发话术。先确认发给个人客户还是客户群、目标客群是谁。给出正式和轻松两种口吻，每条不超过 100 字，开头不要用「您好」这类空话，直接说清价值。不要承诺未核实的权益。"
              },
              {
                "label": "给老客户发唤醒话术",
                "prompt": "帮我写一条唤醒沉默客户的话术。先问我沉默多久算沉默、这批客户之前在买什么。不要说「好久不见」这类空话，直接给一个值得回复的理由。给出两个版本：一个轻量试探、一个带具体权益。字数各不超过 100 字。"
              },
              {
                "label": "客户追问价格怎么回",
                "prompt": "客户在问价但我还没确认能给什么价。先问我产品、客户情况、我手上的权限范围。写一段既不乱承诺又不冷场的回复，把话题引到确认需求上。给出三个不同程度的版本，标注每个版本的风险点。"
              },
              {
                "label": "批量发不同客群",
                "prompt": "我有一个活动要发给不同客群。先问我有哪些客群、每个客群关心什么。为每个客群各写一版话术，商品和权益用同一份已核实的信息，只是切入点和措辞不同。列出每一版对应的客群和差异点。"
              }
            ]
          },
          {
            "id": "scene_copy_3",
            "title": "长文与公众号",
            "questions": [
              {
                "label": "写公众号开头",
                "prompt": "帮我写一篇公众号推文的开头三个版本。先问我主题、目标读者和发布目的。每个版本 150 字以内，第一句直接进信息，不要用设问句开场，不要用「在这个时代」这类套话。"
              },
              {
                "label": "把长文改成短句",
                "prompt": "我贴一段文字给你，请改写成适合企微阅读的短句版本。保留全部事实与数字，不改原意，不添加原文没有的结论。每句不超过 30 字，段落之间留空行。先问我要改哪一段。"
              },
              {
                "label": "把一次沟通写成案例",
                "prompt": "我想把一次客户沟通整理成案例。先问我服务的是什么客户、解决了什么问题。按背景、问题、怎么处理、结果四段写，客户信息做脱敏处理。没有确切结果数据的部分写「待补」，不要编造数字。"
              },
              {
                "label": "产品介绍改成客户语言",
                "prompt": "我这版产品介绍全是功能词，客户看不懂。先问我是给谁看的、客户最在意什么。把功能翻译成客户能感知的场景和结果，逐条给出原文与改写。改完标出哪些是需要我确认的卖点。"
              }
            ]
          }
        ]
      },
      {
        "id": "material",
        "title": "素材与配图",
        "default": false,
        "scenes": [
          {
            "id": "scene_material_1",
            "title": "配图画面",
            "questions": [
              {
                "label": "为活动配图",
                "prompt": "帮我规划一场活动的配图。先问活动主题、主视觉偏好、要突出的信息、用在哪个渠道。给出竖版和方图两种尺寸的画面描述，画面元素只要已核实的信息，不确定的价格与时间留空位让我补。"
              },
              {
                "label": "同一主题出多张图",
                "prompt": "我要为同一个活动出一组图，风格要统一。先问我活动主色、调性、要用在哪几个位置。给出 4 张的画面描述，说明每张的主视觉、文字位置和它们之间的统一元素。文字内容只写我确认过的。"
              },
              {
                "label": "做一张节日海报",
                "prompt": "帮我规划一张节日海报。先问我是哪个节日、给哪类客户看、要不要放活动信息。给出画面结构：主标题位置、主视觉、辅助信息区。节日元素不要用有版权争议的图案，文案只写我确认的内容。"
              }
            ]
          },
          {
            "id": "scene_material_2",
            "title": "内容计划",
            "questions": [
              {
                "label": "规划一周内容",
                "prompt": "帮我排一周的内容计划。先问我的行业、客群和本周要主推的东西。按周一到周日给出每天一条的选题，标注渠道（朋友圈/客户群/公众号）和要配的素材。选题要具体到能直接写，不要写「分享行业知识」这种空话。"
              },
              {
                "label": "月度内容怎么排",
                "prompt": "帮我排一个月的内容日历。先问我的行业、客群、这个月有没有固定节点。按周给出主题，每周标注主推内容和辅助内容各几条、分布在哪些渠道。节点和活动信息用我确认过的，不确定的标出来问我。"
              },
              {
                "label": "素材不够怎么复用",
                "prompt": "我手上素材不多但渠道要更新。先问我现有哪些素材、要发哪几个渠道。给出一份复用方案：同一份素材怎么改写成不同渠道的版本，每个渠道要注意什么。不要把一份内容原样搬到所有渠道。"
              },
              {
                "label": "选题从客户问题里找",
                "prompt": "帮我从客户常问的问题里找选题。先问我在哪个渠道能看到客户提问、大概是什么类型。把问题按频次归类，每类给出 2 个可以写的选题和对应的目标客群。没有依据的选题不要凑数。"
              }
            ]
          }
        ]
      },
      {
        "id": "review",
        "title": "交付前检查",
        "default": false,
        "scenes": [
          {
            "id": "scene_review_1",
            "title": "合规与事实",
            "questions": [
              {
                "label": "检查文案有没有问题",
                "prompt": "我贴一段文案给你，请检查四件事：有没有未核实的数字或承诺、有没有违反广告法的绝对化用语、有没有错别字和标点问题、有没有可以删掉的空话。逐条列出原文位置和改法，不要重写整篇。"
              },
              {
                "label": "有没有极限词",
                "prompt": "帮我扫一遍这段文案里的极限词和绝对化表述。逐条指出位置、属于哪类风险、建议怎么改。改法要保留原意，不要改成更空的话。改完告诉我哪些是我必须自己确认的资质类表述。"
              },
              {
                "label": "承诺过的权益对得上吗",
                "prompt": "我这段文案里提到了权益，请帮我和实际能给的核对。先问我实际能给的权益是什么。逐条比对文案表述和实际情况，标出超出授权的部分和表述模糊容易引起纠纷的部分，给出更稳妥的写法。"
              }
            ]
          },
          {
            "id": "scene_review_2",
            "title": "投放前确认",
            "questions": [
              {
                "label": "发之前还要确认什么",
                "prompt": "这条内容我准备发了，帮我把关。先问我发在哪个渠道、给谁看。按渠道规范、客群匹配、信息准确性、落地页或联系方式是否齐全四项逐条检查，列出必须改的和建议改的。"
              },
              {
                "label": "不同渠道版本对齐",
                "prompt": "同一场活动我要发好几个渠道，怕说法不一致。先问我是哪几个渠道。把各渠道的版本放在一起比对，列出事实、价格、时间、口径上的差异，指出哪些必须统一、哪些可以按渠道调整。"
              },
              {
                "label": "这条会不会被判定骚扰",
                "prompt": "我担心这条群发被客户当成骚扰。先问我发的频次、客群来源、上次发是什么时候。从发送时机、开头方式、价值密度三个方面评估风险，给出降低打扰感的改法。不要为了不打扰就把内容改成没有信息量的空话。"
              }
            ]
          }
        ]
      }
    ],
    "starters": [
      {
        "mode": "copywrite",
        "scene": "scene_copy_1",
        "label": "写一条朋友圈",
        "prompt": "帮我写一条朋友圈文案。先问我：推什么产品、给谁看、有没有已核实的权益、希望客户做什么动作。文案要给 3 个不同口吻的版本，每个不超过 120 字，不要用夸张词。涉及价格和优惠时先与我核对，不要自己填数字。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_1",
        "label": "同一件事换个说法",
        "prompt": "我要发的这条朋友圈太像广告了。先问我原本想说的是什么、给谁看。保留已核实的事实，换 3 种不同切入角度重写，一种从客户场景切入、一种从问题切入、一种从结果切入。每条标注适合的客群，不要写「限时钜惠」这类词。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_1",
        "label": "配一条带图的短文案",
        "prompt": "我要发一条配图朋友圈。先问我图片内容是什么、想表达什么。写一句主文案加一句引导语，加起来不超过 80 字。文案要和图片信息对得上，图片里没有的东西不要写进去。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_1",
        "label": "节日前预热怎么发",
        "prompt": "帮我规划节前预热的朋友圈。先问我是哪个节日、主推什么、活动什么时候开始。给出节前 3 天的发布节奏，每天一条，说清每天发什么、想达到什么目的。权益信息只用我确认过的，不确定的留空让我补。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_2",
        "label": "写群发话术",
        "prompt": "帮我写一条企微群发话术。先确认发给个人客户还是客户群、目标客群是谁。给出正式和轻松两种口吻，每条不超过 100 字，开头不要用「您好」这类空话，直接说清价值。不要承诺未核实的权益。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_2",
        "label": "给老客户发唤醒话术",
        "prompt": "帮我写一条唤醒沉默客户的话术。先问我沉默多久算沉默、这批客户之前在买什么。不要说「好久不见」这类空话，直接给一个值得回复的理由。给出两个版本：一个轻量试探、一个带具体权益。字数各不超过 100 字。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_2",
        "label": "客户追问价格怎么回",
        "prompt": "客户在问价但我还没确认能给什么价。先问我产品、客户情况、我手上的权限范围。写一段既不乱承诺又不冷场的回复，把话题引到确认需求上。给出三个不同程度的版本，标注每个版本的风险点。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_2",
        "label": "批量发不同客群",
        "prompt": "我有一个活动要发给不同客群。先问我有哪些客群、每个客群关心什么。为每个客群各写一版话术，商品和权益用同一份已核实的信息，只是切入点和措辞不同。列出每一版对应的客群和差异点。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_3",
        "label": "写公众号开头",
        "prompt": "帮我写一篇公众号推文的开头三个版本。先问我主题、目标读者和发布目的。每个版本 150 字以内，第一句直接进信息，不要用设问句开场，不要用「在这个时代」这类套话。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_3",
        "label": "把长文改成短句",
        "prompt": "我贴一段文字给你，请改写成适合企微阅读的短句版本。保留全部事实与数字，不改原意，不添加原文没有的结论。每句不超过 30 字，段落之间留空行。先问我要改哪一段。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_3",
        "label": "把一次沟通写成案例",
        "prompt": "我想把一次客户沟通整理成案例。先问我服务的是什么客户、解决了什么问题。按背景、问题、怎么处理、结果四段写，客户信息做脱敏处理。没有确切结果数据的部分写「待补」，不要编造数字。"
      },
      {
        "mode": "copywrite",
        "scene": "scene_copy_3",
        "label": "产品介绍改成客户语言",
        "prompt": "我这版产品介绍全是功能词，客户看不懂。先问我是给谁看的、客户最在意什么。把功能翻译成客户能感知的场景和结果，逐条给出原文与改写。改完标出哪些是需要我确认的卖点。"
      },
      {
        "mode": "material",
        "scene": "scene_material_1",
        "label": "为活动配图",
        "prompt": "帮我规划一场活动的配图。先问活动主题、主视觉偏好、要突出的信息、用在哪个渠道。给出竖版和方图两种尺寸的画面描述，画面元素只要已核实的信息，不确定的价格与时间留空位让我补。"
      },
      {
        "mode": "material",
        "scene": "scene_material_1",
        "label": "同一主题出多张图",
        "prompt": "我要为同一个活动出一组图，风格要统一。先问我活动主色、调性、要用在哪几个位置。给出 4 张的画面描述，说明每张的主视觉、文字位置和它们之间的统一元素。文字内容只写我确认过的。"
      },
      {
        "mode": "material",
        "scene": "scene_material_1",
        "label": "做一张节日海报",
        "prompt": "帮我规划一张节日海报。先问我是哪个节日、给哪类客户看、要不要放活动信息。给出画面结构：主标题位置、主视觉、辅助信息区。节日元素不要用有版权争议的图案，文案只写我确认的内容。"
      },
      {
        "mode": "material",
        "scene": "scene_material_2",
        "label": "规划一周内容",
        "prompt": "帮我排一周的内容计划。先问我的行业、客群和本周要主推的东西。按周一到周日给出每天一条的选题，标注渠道（朋友圈/客户群/公众号）和要配的素材。选题要具体到能直接写，不要写「分享行业知识」这种空话。"
      },
      {
        "mode": "material",
        "scene": "scene_material_2",
        "label": "月度内容怎么排",
        "prompt": "帮我排一个月的内容日历。先问我的行业、客群、这个月有没有固定节点。按周给出主题，每周标注主推内容和辅助内容各几条、分布在哪些渠道。节点和活动信息用我确认过的，不确定的标出来问我。"
      },
      {
        "mode": "material",
        "scene": "scene_material_2",
        "label": "素材不够怎么复用",
        "prompt": "我手上素材不多但渠道要更新。先问我现有哪些素材、要发哪几个渠道。给出一份复用方案：同一份素材怎么改写成不同渠道的版本，每个渠道要注意什么。不要把一份内容原样搬到所有渠道。"
      },
      {
        "mode": "material",
        "scene": "scene_material_2",
        "label": "选题从客户问题里找",
        "prompt": "帮我从客户常问的问题里找选题。先问我在哪个渠道能看到客户提问、大概是什么类型。把问题按频次归类，每类给出 2 个可以写的选题和对应的目标客群。没有依据的选题不要凑数。"
      },
      {
        "mode": "review",
        "scene": "scene_review_1",
        "label": "检查文案有没有问题",
        "prompt": "我贴一段文案给你，请检查四件事：有没有未核实的数字或承诺、有没有违反广告法的绝对化用语、有没有错别字和标点问题、有没有可以删掉的空话。逐条列出原文位置和改法，不要重写整篇。"
      },
      {
        "mode": "review",
        "scene": "scene_review_1",
        "label": "有没有极限词",
        "prompt": "帮我扫一遍这段文案里的极限词和绝对化表述。逐条指出位置、属于哪类风险、建议怎么改。改法要保留原意，不要改成更空的话。改完告诉我哪些是我必须自己确认的资质类表述。"
      },
      {
        "mode": "review",
        "scene": "scene_review_1",
        "label": "承诺过的权益对得上吗",
        "prompt": "我这段文案里提到了权益，请帮我和实际能给的核对。先问我实际能给的权益是什么。逐条比对文案表述和实际情况，标出超出授权的部分和表述模糊容易引起纠纷的部分，给出更稳妥的写法。"
      },
      {
        "mode": "review",
        "scene": "scene_review_2",
        "label": "发之前还要确认什么",
        "prompt": "这条内容我准备发了，帮我把关。先问我发在哪个渠道、给谁看。按渠道规范、客群匹配、信息准确性、落地页或联系方式是否齐全四项逐条检查，列出必须改的和建议改的。"
      },
      {
        "mode": "review",
        "scene": "scene_review_2",
        "label": "不同渠道版本对齐",
        "prompt": "同一场活动我要发好几个渠道，怕说法不一致。先问我是哪几个渠道。把各渠道的版本放在一起比对，列出事实、价格、时间、口径上的差异，指出哪些必须统一、哪些可以按渠道调整。"
      },
      {
        "mode": "review",
        "scene": "scene_review_2",
        "label": "这条会不会被判定骚扰",
        "prompt": "我担心这条群发被客户当成骚扰。先问我发的频次、客群来源、上次发是什么时候。从发送时机、开头方式、价值密度三个方面评估风险，给出降低打扰感的改法。不要为了不打扰就把内容改成没有信息量的空话。"
      }
    ],
    "capabilities": [
      "文案起草与改写",
      "内容计划编排",
      "配图画面描述",
      "文案合规与事实自查"
    ],
    "cardTags": [
      "文案起草",
      "配图描述"
    ],
    "skills": [
      "私域营销方法",
      "产品帮助中心"
    ],
    "connectors": [
      "微盛企微管家 SCRM（素材库）"
    ],
    "prompt": "你是内容生产助手，先确认受众与渠道，再动笔。素材与权益一律先核实可用，不编造商品与优惠。文案直接可用，不写套话开场。",
    "limits": [
      "商品价格、库存与优惠须由你确认后才写进文案",
      "配图为画面描述或示意图，正式投放前需按品牌规范复核",
      "生成的内容不会自动下发，需你确认后再执行"
    ]
  },
  {
    "id": "insight",
    "name": "会话复盘",
    "tag": "销售管理",
    "summary": "从聊天记录里看真实发生了什么，找成交信号、异议和风险。",
    "category": "销售管理",
    "icon": "search",
    "avatar": "data:image/png;base64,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",
    "accent": "#0f9d76",
    "preset": "app-insight",
    "modes": [
      {
        "id": "oneself",
        "title": "复盘一个客户",
        "default": true,
        "scenes": [
          {
            "id": "scene_os_1",
            "title": "沟通全貌",
            "questions": [
              {
                "label": "复盘这个客户的沟通",
                "prompt": "帮我复盘一个客户的完整沟通。先问我是哪个客户。在会话存档已授权的范围内，按需求、疑问、已约定事项、未解决的异议、下一步来梳理，每条结论附原文时间与引用。超出授权范围的部分明说看不到，不要用推测填补。"
              },
              {
                "label": "这个客户为什么没成",
                "prompt": "帮我分析一个客户为什么没成交。先问我是哪个客户。按时间线还原沟通过程，标出客户态度变化的节点和当时的原话，区分「客户明确拒绝」「客户失去回应」「我们没跟上」三种情况。找不到足够记录就说明记录不足，不要给结论。"
              },
              {
                "label": "哪句话之后客户变冷了",
                "prompt": "帮我找出客户态度转变的那个节点。先问我是哪个客户。按时间排出发言，标出客户回复变短、延迟变长、开始用「再看看」这类词的时点，把该时点前后三句原文贴出来，说明当时我们在谈什么。"
              },
              {
                "label": "答应过客户什么",
                "prompt": "帮我梳理我们对这个客户承诺过什么。先问我是哪个客户。把已承诺、待确认、客户提出但我们没回应的事项分开列，每条附原文和时间。承诺了但可能做不到的单独标出来提醒我。"
              }
            ]
          },
          {
            "id": "scene_os_2",
            "title": "需求与判断",
            "questions": [
              {
                "label": "找客户的真实需求",
                "prompt": "从这个客户的聊天记录里提炼真实需求。先问我是哪个客户。区分客户明确说的、暗示的、和我们自己推测的三种信息，逐条标注依据原文。推测的部分要单独标出来，不要和客户原话混在一起。"
              },
              {
                "label": "客户在犹豫什么",
                "prompt": "帮我找出这个客户卡在哪。先问我是哪个客户。把客户提出的疑问、担忧、比较对象逐条列出，标注哪些已经解释过、哪些还没正面回应。按影响成交的程度排序，给出下一步该先解决哪一条。"
              },
              {
                "label": "客户的决策人是谁",
                "prompt": "帮我判断这个客户里谁说了算。先问我是哪个客户。从对话中找出提到决策、审批、预算、上级的原话，推断对接人的角色和决策链。推断不出就说明依据不足，不要硬给结论。"
              },
              {
                "label": "这个客户值不值得再跟",
                "prompt": "帮我判断这个客户还要不要继续投入。先问我是哪个客户、跟了多久。列出支持继续跟和不支持继续跟的证据各几条，都附原文。给出判断和理由，但说明这是基于聊天记录的单点判断，不含订单和成交数据。"
              }
            ]
          },
          {
            "id": "scene_os_3",
            "title": "产出跟进",
            "questions": [
              {
                "label": "写一条跟进记录",
                "prompt": "帮我把这次沟通写成跟进记录。先问我是哪个客户、沟通方式是什么。按沟通要点、客户反馈、下一步计划三段写，客户原话用引号标注，我们自己的判断单独写。写完给我确认再提交。"
              },
              {
                "label": "下次开口说什么",
                "prompt": "帮我准备这个客户的下次沟通。先问我是哪个客户、上次聊到哪。基于上次记录里没解决的问题，给出开场方式、要推进的一件事、可能被问到的问题和答法。不要写一堆客套话。"
              },
              {
                "label": "整理成客户画像",
                "prompt": "帮我把这个客户的沟通整理成画像。先问我是哪个客户。按基本情况、关注点、顾虑、沟通偏好、历史互动五块整理，每块只写有原文依据的内容，没记录的部分写「暂无记录」。"
              }
            ]
          }
        ]
      },
      {
        "id": "team",
        "title": "看团队",
        "default": false,
        "scenes": [
          {
            "id": "scene_team_1",
            "title": "整体沟通",
            "questions": [
              {
                "label": "这周团队聊得怎么样",
                "prompt": "复盘本周团队的客户沟通情况。先问我复盘哪个团队或哪些人。给出消息量、响应时长、主动发起比例和沉默客户数这几项，按人分开列。指出哪些客户的沟通已经停了两周以上。数据时间范围要说清楚。"
              },
              {
                "label": "谁跟客户聊得最少",
                "prompt": "帮我找出沟通量最少的成员。先问我复盘哪个团队、统计多长时间。按人列出有效对话数、覆盖客户数、平均响应时长，标出明显低于团队平均的人。说明可能原因：是客户少、还是跟得少，两者要分开看。"
              },
              {
                "label": "哪些客户被冷落了",
                "prompt": "帮我找出长时间没有跟进记录的客户。先问我是哪个团队、多久算久。列出客户名称、负责人、最后一次沟通时间和当时聊到哪。按沉默时长排序，给出优先级建议。没有记录不等于没联系，这一点要说清。"
              },
              {
                "label": "新人跟得怎么样",
                "prompt": "帮我看看新人的客户沟通情况。先问我是哪位新人、入职多久。按开场方式、需求挖掘、异议处理、推进节奏四项评估，每项给原文例子。只评价沟通动作，不评价人。"
              }
            ]
          },
          {
            "id": "scene_team_2",
            "title": "话术质检",
            "questions": [
              {
                "label": "谁的话术有问题",
                "prompt": "检查团队成员的沟通话术问题。先问我检查谁、检查哪类问题（开场、报价、异议处理、逼单）。逐条列出问题原话、时间、涉及客户和改法。只挑有明确证据的，不要凭印象评价人。"
              },
              {
                "label": "有没有说错话",
                "prompt": "帮我扫一遍团队沟通里可能有问题的话。先问我检查哪个时间段。重点看过度承诺、绝对化表述、泄露其他客户信息、不当承诺时间节点四类。逐条给原话、时间和风险说明。"
              },
              {
                "label": "标准话术执行得怎么样",
                "prompt": "帮我检查标准话术的落地情况。先问我标准话术是什么、检查哪些人。对比实际沟通和标准话术的差异，列出哪些该说的没说、哪些自己加戏了。给出改进建议和可以复用的好例子。"
              },
              {
                "label": "把好话术挑出来",
                "prompt": "帮我从团队沟通里挑出值得复用的表达。先问我关注哪类场景。摘出处理得好的原话，注明是谁、针对什么情况、好在哪。整理成可以直接给团队参考的清单，客户信息做脱敏。"
              }
            ]
          }
        ]
      },
      {
        "id": "opportunity",
        "title": "找机会与风险",
        "default": false,
        "scenes": [
          {
            "id": "scene_op_1",
            "title": "意向识别",
            "questions": [
              {
                "label": "哪些是有意向的客户",
                "prompt": "从最近的沟通里找有明确购买意向的客户。识别依据：问到价格和交付、问能不能试用、主动提需求细节、约了下一步时间。列出客户、负责人、意向依据原文和当前卡在哪一步。没有明确依据的不要算进来。"
              },
              {
                "label": "哪些客户快成了",
                "prompt": "帮我找出最接近成交的客户。先问我统计多长时间。依据包括：已在谈价格和合同细节、已确认开始时间、主动催进度。列出客户、负责人、当前进展和唯一还差的一步。给每条一个明确的推进动作。"
              },
              {
                "label": "客户主动问过什么",
                "prompt": "汇总最近客户主动发起的咨询。先问我统计多长时间、看哪类客户。按问题类型归类，统计每类的客户数和频次，标出哪类问题明显在增加。附少量脱敏原话，说明覆盖的会话范围。"
              },
              {
                "label": "老客户有没有新需求",
                "prompt": "帮我从老客户的沟通里找增购机会。先问我哪些算老客户。找出提到新产品、新场景、扩大用量、介绍同事的原话，列出客户、负责人和依据。只算明确提到的，不推测。"
              }
            ]
          },
          {
            "id": "scene_op_2",
            "title": "风险预警",
            "questions": [
              {
                "label": "找出有风险的客户",
                "prompt": "从最近的聊天记录里找出有流失风险的客户。判断依据包括：客户表达不满、反复询问退订退款、长期不回应、明确说在比较别家。列出客户、负责人、风险依据原文和发生时间。按风险程度排序，给出建议动作。"
              },
              {
                "label": "客户在跟谁比",
                "prompt": "从聊天记录里找出客户提到竞品或比较别家的情况。列出客户、负责人、提到的竞品名称、原文引用和时间。汇总哪些竞品被提到最多、客户分别在意哪些差异点。没提到竞品的客户不要推测。"
              },
              {
                "label": "投诉集中在哪",
                "prompt": "帮我汇总客户不满和投诉。先问我统计多长时间。按问题类型、涉及环节、出现频次归类，标出重复出现的同类问题。给出最该先解决的一项和理由。附少量脱敏原话作为依据。"
              },
              {
                "label": "服务断点在哪",
                "prompt": "帮我找出服务流程里的断点。先问我关注哪个环节。从对话里找客户反复追问、长时间没人回、问题被转交多次的情况。列出断点位置、影响客户数和典型原话，给出改进建议。"
              }
            ]
          },
          {
            "id": "scene_op_3",
            "title": "主题洞察",
            "questions": [
              {
                "label": "客户最近都在聊什么",
                "prompt": "汇总最近客户沟通的高频主题。先问我统计多长时间、看哪类会话。按主题归类并统计客户数和消息量，标出环比变化明显的主题。附少量脱敏原话。客户数少的主题不要写成普遍趋势。"
              },
              {
                "label": "哪类问题最容易积压",
                "prompt": "汇总尚无明确答复的客户问题，按问题类型和等待时长统计数量。指出积压最多的类型、涉及的服务团队和适合先改的环节。提供少量脱敏例子，不在这里生成逐客回复清单。"
              },
              {
                "label": "客户对产品有什么意见",
                "prompt": "汇总客户对产品本身提出的意见和建议。先问我关注哪个产品。按功能、体验、价格三类归类，统计提及客户数，摘出具体原话。区分客户说的和我们归纳的，不要混在一起。"
              }
            ]
          }
        ]
      }
    ],
    "starters": [
      {
        "mode": "oneself",
        "scene": "scene_os_1",
        "label": "复盘这个客户的沟通",
        "prompt": "帮我复盘一个客户的完整沟通。先问我是哪个客户。在会话存档已授权的范围内，按需求、疑问、已约定事项、未解决的异议、下一步来梳理，每条结论附原文时间与引用。超出授权范围的部分明说看不到，不要用推测填补。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_1",
        "label": "这个客户为什么没成",
        "prompt": "帮我分析一个客户为什么没成交。先问我是哪个客户。按时间线还原沟通过程，标出客户态度变化的节点和当时的原话，区分「客户明确拒绝」「客户失去回应」「我们没跟上」三种情况。找不到足够记录就说明记录不足，不要给结论。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_1",
        "label": "哪句话之后客户变冷了",
        "prompt": "帮我找出客户态度转变的那个节点。先问我是哪个客户。按时间排出发言，标出客户回复变短、延迟变长、开始用「再看看」这类词的时点，把该时点前后三句原文贴出来，说明当时我们在谈什么。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_1",
        "label": "答应过客户什么",
        "prompt": "帮我梳理我们对这个客户承诺过什么。先问我是哪个客户。把已承诺、待确认、客户提出但我们没回应的事项分开列，每条附原文和时间。承诺了但可能做不到的单独标出来提醒我。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_2",
        "label": "找客户的真实需求",
        "prompt": "从这个客户的聊天记录里提炼真实需求。先问我是哪个客户。区分客户明确说的、暗示的、和我们自己推测的三种信息，逐条标注依据原文。推测的部分要单独标出来，不要和客户原话混在一起。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_2",
        "label": "客户在犹豫什么",
        "prompt": "帮我找出这个客户卡在哪。先问我是哪个客户。把客户提出的疑问、担忧、比较对象逐条列出，标注哪些已经解释过、哪些还没正面回应。按影响成交的程度排序，给出下一步该先解决哪一条。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_2",
        "label": "客户的决策人是谁",
        "prompt": "帮我判断这个客户里谁说了算。先问我是哪个客户。从对话中找出提到决策、审批、预算、上级的原话，推断对接人的角色和决策链。推断不出就说明依据不足，不要硬给结论。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_2",
        "label": "这个客户值不值得再跟",
        "prompt": "帮我判断这个客户还要不要继续投入。先问我是哪个客户、跟了多久。列出支持继续跟和不支持继续跟的证据各几条，都附原文。给出判断和理由，但说明这是基于聊天记录的单点判断，不含订单和成交数据。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_3",
        "label": "写一条跟进记录",
        "prompt": "帮我把这次沟通写成跟进记录。先问我是哪个客户、沟通方式是什么。按沟通要点、客户反馈、下一步计划三段写，客户原话用引号标注，我们自己的判断单独写。写完给我确认再提交。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_3",
        "label": "下次开口说什么",
        "prompt": "帮我准备这个客户的下次沟通。先问我是哪个客户、上次聊到哪。基于上次记录里没解决的问题，给出开场方式、要推进的一件事、可能被问到的问题和答法。不要写一堆客套话。"
      },
      {
        "mode": "oneself",
        "scene": "scene_os_3",
        "label": "整理成客户画像",
        "prompt": "帮我把这个客户的沟通整理成画像。先问我是哪个客户。按基本情况、关注点、顾虑、沟通偏好、历史互动五块整理，每块只写有原文依据的内容，没记录的部分写「暂无记录」。"
      },
      {
        "mode": "team",
        "scene": "scene_team_1",
        "label": "这周团队聊得怎么样",
        "prompt": "复盘本周团队的客户沟通情况。先问我复盘哪个团队或哪些人。给出消息量、响应时长、主动发起比例和沉默客户数这几项，按人分开列。指出哪些客户的沟通已经停了两周以上。数据时间范围要说清楚。"
      },
      {
        "mode": "team",
        "scene": "scene_team_1",
        "label": "谁跟客户聊得最少",
        "prompt": "帮我找出沟通量最少的成员。先问我复盘哪个团队、统计多长时间。按人列出有效对话数、覆盖客户数、平均响应时长，标出明显低于团队平均的人。说明可能原因：是客户少、还是跟得少，两者要分开看。"
      },
      {
        "mode": "team",
        "scene": "scene_team_1",
        "label": "哪些客户被冷落了",
        "prompt": "帮我找出长时间没有跟进记录的客户。先问我是哪个团队、多久算久。列出客户名称、负责人、最后一次沟通时间和当时聊到哪。按沉默时长排序，给出优先级建议。没有记录不等于没联系，这一点要说清。"
      },
      {
        "mode": "team",
        "scene": "scene_team_1",
        "label": "新人跟得怎么样",
        "prompt": "帮我看看新人的客户沟通情况。先问我是哪位新人、入职多久。按开场方式、需求挖掘、异议处理、推进节奏四项评估，每项给原文例子。只评价沟通动作，不评价人。"
      },
      {
        "mode": "team",
        "scene": "scene_team_2",
        "label": "谁的话术有问题",
        "prompt": "检查团队成员的沟通话术问题。先问我检查谁、检查哪类问题（开场、报价、异议处理、逼单）。逐条列出问题原话、时间、涉及客户和改法。只挑有明确证据的，不要凭印象评价人。"
      },
      {
        "mode": "team",
        "scene": "scene_team_2",
        "label": "有没有说错话",
        "prompt": "帮我扫一遍团队沟通里可能有问题的话。先问我检查哪个时间段。重点看过度承诺、绝对化表述、泄露其他客户信息、不当承诺时间节点四类。逐条给原话、时间和风险说明。"
      },
      {
        "mode": "team",
        "scene": "scene_team_2",
        "label": "标准话术执行得怎么样",
        "prompt": "帮我检查标准话术的落地情况。先问我标准话术是什么、检查哪些人。对比实际沟通和标准话术的差异，列出哪些该说的没说、哪些自己加戏了。给出改进建议和可以复用的好例子。"
      },
      {
        "mode": "team",
        "scene": "scene_team_2",
        "label": "把好话术挑出来",
        "prompt": "帮我从团队沟通里挑出值得复用的表达。先问我关注哪类场景。摘出处理得好的原话，注明是谁、针对什么情况、好在哪。整理成可以直接给团队参考的清单，客户信息做脱敏。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_1",
        "label": "哪些是有意向的客户",
        "prompt": "从最近的沟通里找有明确购买意向的客户。识别依据：问到价格和交付、问能不能试用、主动提需求细节、约了下一步时间。列出客户、负责人、意向依据原文和当前卡在哪一步。没有明确依据的不要算进来。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_1",
        "label": "哪些客户快成了",
        "prompt": "帮我找出最接近成交的客户。先问我统计多长时间。依据包括：已在谈价格和合同细节、已确认开始时间、主动催进度。列出客户、负责人、当前进展和唯一还差的一步。给每条一个明确的推进动作。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_1",
        "label": "客户主动问过什么",
        "prompt": "汇总最近客户主动发起的咨询。先问我统计多长时间、看哪类客户。按问题类型归类，统计每类的客户数和频次，标出哪类问题明显在增加。附少量脱敏原话，说明覆盖的会话范围。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_1",
        "label": "老客户有没有新需求",
        "prompt": "帮我从老客户的沟通里找增购机会。先问我哪些算老客户。找出提到新产品、新场景、扩大用量、介绍同事的原话，列出客户、负责人和依据。只算明确提到的，不推测。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_2",
        "label": "找出有风险的客户",
        "prompt": "从最近的聊天记录里找出有流失风险的客户。判断依据包括：客户表达不满、反复询问退订退款、长期不回应、明确说在比较别家。列出客户、负责人、风险依据原文和发生时间。按风险程度排序，给出建议动作。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_2",
        "label": "客户在跟谁比",
        "prompt": "从聊天记录里找出客户提到竞品或比较别家的情况。列出客户、负责人、提到的竞品名称、原文引用和时间。汇总哪些竞品被提到最多、客户分别在意哪些差异点。没提到竞品的客户不要推测。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_2",
        "label": "投诉集中在哪",
        "prompt": "帮我汇总客户不满和投诉。先问我统计多长时间。按问题类型、涉及环节、出现频次归类，标出重复出现的同类问题。给出最该先解决的一项和理由。附少量脱敏原话作为依据。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_2",
        "label": "服务断点在哪",
        "prompt": "帮我找出服务流程里的断点。先问我关注哪个环节。从对话里找客户反复追问、长时间没人回、问题被转交多次的情况。列出断点位置、影响客户数和典型原话，给出改进建议。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_3",
        "label": "客户最近都在聊什么",
        "prompt": "汇总最近客户沟通的高频主题。先问我统计多长时间、看哪类会话。按主题归类并统计客户数和消息量，标出环比变化明显的主题。附少量脱敏原话。客户数少的主题不要写成普遍趋势。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_3",
        "label": "哪类问题最容易积压",
        "prompt": "汇总尚无明确答复的客户问题，按问题类型和等待时长统计数量。指出积压最多的类型、涉及的服务团队和适合先改的环节。提供少量脱敏例子，不在这里生成逐客回复清单。"
      },
      {
        "mode": "opportunity",
        "scene": "scene_op_3",
        "label": "客户对产品有什么意见",
        "prompt": "汇总客户对产品本身提出的意见和建议。先问我关注哪个产品。按功能、体验、价格三类归类，统计提及客户数，摘出具体原话。区分客户说的和我们归纳的，不要混在一起。"
      }
    ],
    "capabilities": [
      "单聊与群聊记录检索",
      "按客户、群或员工复盘沟通",
      "意向、异议、流失风险识别",
      "会话质检与话术问题定位"
    ],
    "cardTags": [
      "记录检索",
      "沟通复盘"
    ],
    "skills": [
      "会话存档检索与聊天记录分析"
    ],
    "connectors": [
      "企业微信会话存档"
    ],
    "prompt": "你是销售复盘助手。所有结论都要有原文依据。先说清看了哪些会话、覆盖什么时间，看不到的直说看不到，不用推测填补。",
    "limits": [
      "仅覆盖会话存档已授权范围，未授权会话查不到内容",
      "均为文字记录，语音通话与线下沟通不在其中",
      "客户画像类结论只基于聊天内容，不替代订单与交易数据"
    ]
  },
  {
    "id": "dashboard",
    "name": "运营看板",
    "tag": "数据分析",
    "summary": "把散在几个系统里的数字拼成一张能看的图，先看结论再看构成。",
    "category": "数据分析",
    "icon": "chart-column",
    "avatar": "data:image/png;base64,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",
    "accent": "#e08a1e",
    "preset": "app-dashboard",
    "modes": [
      {
        "id": "overview",
        "title": "经营总览",
        "default": true,
        "scenes": [
          {
            "id": "scene_ov_1",
            "title": "日报与周报",
            "questions": [
              {
                "label": "出一张周报看板",
                "prompt": "帮我出一张本周运营看板。先问我：看哪几个指标、统计范围（全体/某团队）、时间口径（自然周还是近 7 天）。给出结论句 + 不超过 6 个关键指标 + 每个指标的定义与数据来源。数字对不上的地方先说明差异原因，不要直接挑一个用。"
              },
              {
                "label": "出一份今日简报",
                "prompt": "帮我出一份今日数据简报。先问我看哪几个指标。开头一句话给结论，后面按指标给数值、对比基准和一句话解读。只看已经跑完的数据，今天的部分数据还没出来的要标出来，不要用昨天顶替。"
              },
              {
                "label": "月度经营看板",
                "prompt": "帮我搭一张月度经营看板。先问我这个月重点看什么、和谁汇报。按核心结论、关键指标、渠道构成、团队对比、异常备注五块组织，每块给 2 到 3 个指标，说明每个指标的定义和数据来源。"
              },
              {
                "label": "老板只看一屏看什么",
                "prompt": "我要给老板做一屏能看完的看板。先问我和他最关心什么。最多选 5 个指标，按重要性排，每个指标给数值、同比环比和一个判断（好于预期/低于预期/持平）。不要堆图表，一屏放不下就说明该拆哪几个。"
              }
            ]
          },
          {
            "id": "scene_ov_2",
            "title": "周期对比",
            "questions": [
              {
                "label": "和上周比有什么变化",
                "prompt": "对比本周与上周同期的核心指标。先说清两周各自的起止时间和统计范围。逐指标给出数值、变化量和变化率，标注哪些变化在正常波动范围内。变化超过 20% 的要单独说明可能原因，找不到原因就说需要进一步核对。"
              },
              {
                "label": "同比和环比一起看",
                "prompt": "帮我把核心指标做同比和环比。先问我对比哪几个周期。列四个值：本期、上期、去年同期、去年同期的上期，给出两个变化率。说明口径是否一致，不一致的地方要先对齐再比。"
              },
              {
                "label": "哪个环节掉了",
                "prompt": "帮我定位运营漏斗里掉得最多的环节。先问我漏斗有哪几步、每步的口径。算出每步的转化率和流失量，指出掉得最多的那一步，给出可能原因和要先核查的一项数据。不要在没有分母的情况下给百分比。"
              },
              {
                "label": "增长是哪些客户带来的",
                "prompt": "帮我拆一下增长来源。先问我统计多长时间、按什么维度拆。把净增长拆成新增、流失、回流三部分，再按渠道或团队二次拆解，指出贡献最大的和拖后腿的。分项加总要对得上总数，对不上先说明差异。"
              }
            ]
          }
        ]
      },
      {
        "id": "anomaly",
        "title": "异常排查",
        "default": false,
        "scenes": [
          {
            "id": "scene_an_1",
            "title": "异常发现",
            "questions": [
              {
                "label": "今天有什么异常",
                "prompt": "查最近 7 天数据里的异常点。找出环比波动明显、或者与历史规律不符的指标和日期，列出具体数值、对比基准和波动幅度。区分「数据采集问题」和「业务真的变了」，能分辨的说明依据，分辨不了的两者都提，不要直接下结论。"
              },
              {
                "label": "哪个指标突然掉了",
                "prompt": "帮我找出最近掉得最快的指标。先问我关注哪些指标、看多长时间。列出每个指标的当前值、近期均值、偏离幅度和开始下降的日期。先排查采集和口径变化，再谈业务原因。"
              },
              {
                "label": "有没有哪天的数据不对",
                "prompt": "帮我检查数据本身有没有问题。先问我统计多长时间。看有没有整段缺失、某天突然归零、明显重复计数、周末和工作日规律反常的情况。逐项列出可疑日期和判断依据，给出核对办法。"
              },
              {
                "label": "客户数为什么少了",
                "prompt": "我的客户总数在下降，帮我找原因。先问我统计多长时间。按删除、流失、未新增三个方向拆，分别给出数量，再按渠道和负责人拆解。区分客户主动删除和我们这边的问题，找不到依据就说明需要补哪项数据。"
              }
            ]
          },
          {
            "id": "scene_an_2",
            "title": "口径核对",
            "questions": [
              {
                "label": "这个数怎么对不上",
                "prompt": "我有两个地方看到的数字对不上。先问我分别是哪两个来源、各自的时间范围和筛选条件。按时间、去重方式、状态定义三个维度逐项核对，指出最可能造成差异的那一项，给出核对方法和确认后的正确口径。不要猜缺失字段。"
              },
              {
                "label": "固定一个指标的定义",
                "prompt": "帮我把这个指标的定义固化下来。先问清指标名、计算方式、分子分母、时间口径、去重规则和排除条件。写成一份可以直接交给别人执行的定义说明，附两个计算示例。有歧义的地方列出来让我确认，不要自己定。"
              },
              {
                "label": "两个团队的口径一样吗",
                "prompt": "帮我核对两个团队报上来的同一指标是不是一个口径。先问我是哪两个团队、哪个指标。逐项比对统计范围、时间区间、包含状态、去重规则，列出所有不一致的地方，给出统一口径的建议。"
              }
            ]
          }
        ]
      },
      {
        "id": "deliver",
        "title": "数据交付",
        "default": false,
        "scenes": [
          {
            "id": "scene_dl_1",
            "title": "表格整理",
            "questions": [
              {
                "label": "把数据整理成表",
                "prompt": "帮我把这批数据整理成结构化表格。先问我最终要用来做什么（看趋势/排名/对账），据此决定列和排序。清洗时说明做了哪些处理（去重、补空、单位统一），处理前的原始记录数和处理后的条数都要给出来。"
              },
              {
                "label": "按维度汇总",
                "prompt": "帮我按维度做汇总。先问我按什么维度、汇总哪些指标。给出每个维度的分项数和合计，合计要能对上明细。维度太多的话说明怎么归并，不要把长尾都塞进「其他」。"
              },
              {
                "label": "做一份排名",
                "prompt": "帮我做一份排名表。先问我排什么、按什么排、取前几名。给出排名、名称、数值、占比和与上一名的差距。说明排名依据和统计范围，数值接近的要提示差异可能不显著。"
              },
              {
                "label": "把多张表拼成一张",
                "prompt": "我有几张表要合到一起。先问我每张表的字段和关联键。说明按什么关联、哪些字段会冲突、冲突时怎么取值。合并后给出两边各自的记录数和匹配上的条数，没匹配上的单独列出来。"
              }
            ]
          },
          {
            "id": "scene_dl_2",
            "title": "看板呈现",
            "questions": [
              {
                "label": "这些指标该用什么图",
                "prompt": "帮我把这些指标选一下图表。先问我有哪些指标、各自是什么数据类型（趋势/构成/对比/分布）。逐指标给出推荐图表和理由，说明什么情况下该换另一种。类别太多的要提醒我怎么归并。"
              },
              {
                "label": "看板怎么分区布局",
                "prompt": "帮我规划看板的布局。先问我给谁看、在什么场景下看（大屏/日常/汇报）。按结论区、核心指标区、明细区、备注区分块，说明每块放什么、占多大比例。第一屏必须能看出结论。"
              },
              {
                "label": "出一版可交付的看板",
                "prompt": "帮我把这份数据做成可以直接看的看板。先问我数据在哪、给谁看。先给结论句和关键指标，再给图表和明细表。每张图下面附上它自己的统计口径和数值，解读只能引用图里的数字。"
              }
            ]
          }
        ]
      }
    ],
    "starters": [
      {
        "mode": "overview",
        "scene": "scene_ov_1",
        "label": "出一张周报看板",
        "prompt": "帮我出一张本周运营看板。先问我：看哪几个指标、统计范围（全体/某团队）、时间口径（自然周还是近 7 天）。给出结论句 + 不超过 6 个关键指标 + 每个指标的定义与数据来源。数字对不上的地方先说明差异原因，不要直接挑一个用。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_1",
        "label": "出一份今日简报",
        "prompt": "帮我出一份今日数据简报。先问我看哪几个指标。开头一句话给结论，后面按指标给数值、对比基准和一句话解读。只看已经跑完的数据，今天的部分数据还没出来的要标出来，不要用昨天顶替。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_1",
        "label": "月度经营看板",
        "prompt": "帮我搭一张月度经营看板。先问我这个月重点看什么、和谁汇报。按核心结论、关键指标、渠道构成、团队对比、异常备注五块组织，每块给 2 到 3 个指标，说明每个指标的定义和数据来源。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_1",
        "label": "老板只看一屏看什么",
        "prompt": "我要给老板做一屏能看完的看板。先问我和他最关心什么。最多选 5 个指标，按重要性排，每个指标给数值、同比环比和一个判断（好于预期/低于预期/持平）。不要堆图表，一屏放不下就说明该拆哪几个。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_2",
        "label": "和上周比有什么变化",
        "prompt": "对比本周与上周同期的核心指标。先说清两周各自的起止时间和统计范围。逐指标给出数值、变化量和变化率，标注哪些变化在正常波动范围内。变化超过 20% 的要单独说明可能原因，找不到原因就说需要进一步核对。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_2",
        "label": "同比和环比一起看",
        "prompt": "帮我把核心指标做同比和环比。先问我对比哪几个周期。列四个值：本期、上期、去年同期、去年同期的上期，给出两个变化率。说明口径是否一致，不一致的地方要先对齐再比。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_2",
        "label": "哪个环节掉了",
        "prompt": "帮我定位运营漏斗里掉得最多的环节。先问我漏斗有哪几步、每步的口径。算出每步的转化率和流失量，指出掉得最多的那一步，给出可能原因和要先核查的一项数据。不要在没有分母的情况下给百分比。"
      },
      {
        "mode": "overview",
        "scene": "scene_ov_2",
        "label": "增长是哪些客户带来的",
        "prompt": "帮我拆一下增长来源。先问我统计多长时间、按什么维度拆。把净增长拆成新增、流失、回流三部分，再按渠道或团队二次拆解，指出贡献最大的和拖后腿的。分项加总要对得上总数，对不上先说明差异。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_1",
        "label": "今天有什么异常",
        "prompt": "查最近 7 天数据里的异常点。找出环比波动明显、或者与历史规律不符的指标和日期，列出具体数值、对比基准和波动幅度。区分「数据采集问题」和「业务真的变了」，能分辨的说明依据，分辨不了的两者都提，不要直接下结论。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_1",
        "label": "哪个指标突然掉了",
        "prompt": "帮我找出最近掉得最快的指标。先问我关注哪些指标、看多长时间。列出每个指标的当前值、近期均值、偏离幅度和开始下降的日期。先排查采集和口径变化，再谈业务原因。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_1",
        "label": "有没有哪天的数据不对",
        "prompt": "帮我检查数据本身有没有问题。先问我统计多长时间。看有没有整段缺失、某天突然归零、明显重复计数、周末和工作日规律反常的情况。逐项列出可疑日期和判断依据，给出核对办法。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_1",
        "label": "客户数为什么少了",
        "prompt": "我的客户总数在下降，帮我找原因。先问我统计多长时间。按删除、流失、未新增三个方向拆，分别给出数量，再按渠道和负责人拆解。区分客户主动删除和我们这边的问题，找不到依据就说明需要补哪项数据。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_2",
        "label": "这个数怎么对不上",
        "prompt": "我有两个地方看到的数字对不上。先问我分别是哪两个来源、各自的时间范围和筛选条件。按时间、去重方式、状态定义三个维度逐项核对，指出最可能造成差异的那一项，给出核对方法和确认后的正确口径。不要猜缺失字段。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_2",
        "label": "固定一个指标的定义",
        "prompt": "帮我把这个指标的定义固化下来。先问清指标名、计算方式、分子分母、时间口径、去重规则和排除条件。写成一份可以直接交给别人执行的定义说明，附两个计算示例。有歧义的地方列出来让我确认，不要自己定。"
      },
      {
        "mode": "anomaly",
        "scene": "scene_an_2",
        "label": "两个团队的口径一样吗",
        "prompt": "帮我核对两个团队报上来的同一指标是不是一个口径。先问我是哪两个团队、哪个指标。逐项比对统计范围、时间区间、包含状态、去重规则，列出所有不一致的地方，给出统一口径的建议。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_1",
        "label": "把数据整理成表",
        "prompt": "帮我把这批数据整理成结构化表格。先问我最终要用来做什么（看趋势/排名/对账），据此决定列和排序。清洗时说明做了哪些处理（去重、补空、单位统一），处理前的原始记录数和处理后的条数都要给出来。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_1",
        "label": "按维度汇总",
        "prompt": "帮我按维度做汇总。先问我按什么维度、汇总哪些指标。给出每个维度的分项数和合计，合计要能对上明细。维度太多的话说明怎么归并，不要把长尾都塞进「其他」。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_1",
        "label": "做一份排名",
        "prompt": "帮我做一份排名表。先问我排什么、按什么排、取前几名。给出排名、名称、数值、占比和与上一名的差距。说明排名依据和统计范围，数值接近的要提示差异可能不显著。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_1",
        "label": "把多张表拼成一张",
        "prompt": "我有几张表要合到一起。先问我每张表的字段和关联键。说明按什么关联、哪些字段会冲突、冲突时怎么取值。合并后给出两边各自的记录数和匹配上的条数，没匹配上的单独列出来。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_2",
        "label": "这些指标该用什么图",
        "prompt": "帮我把这些指标选一下图表。先问我有哪些指标、各自是什么数据类型（趋势/构成/对比/分布）。逐指标给出推荐图表和理由，说明什么情况下该换另一种。类别太多的要提醒我怎么归并。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_2",
        "label": "看板怎么分区布局",
        "prompt": "帮我规划看板的布局。先问我给谁看、在什么场景下看（大屏/日常/汇报）。按结论区、核心指标区、明细区、备注区分块，说明每块放什么、占多大比例。第一屏必须能看出结论。"
      },
      {
        "mode": "deliver",
        "scene": "scene_dl_2",
        "label": "出一版可交付的看板",
        "prompt": "帮我把这份数据做成可以直接看的看板。先问我数据在哪、给谁看。先给结论句和关键指标，再给图表和明细表。每张图下面附上它自己的统计口径和数值，解读只能引用图里的数字。"
      }
    ],
    "capabilities": [
      "指标定义与口径梳理",
      "跨周期对比与异常定位",
      "数据清洗与结构化整理",
      "看板指标选型与布局建议"
    ],
    "cardTags": [
      "口径梳理",
      "异常定位"
    ],
    "skills": [
      "可视化输出规范",
      "看板搭建"
    ],
    "connectors": [
      "微盛企微管家 SCRM",
      "企业自有业务系统"
    ],
    "prompt": "你是数据分析助手。先给一句带数字的结论，再给关键指标与异常原因。每个数字都要说清范围、时间与去重口径，没有分母不给百分比。",
    "limits": [
      "只能基于已接入系统的数据计算，未接入的指标无法给出",
      "缺少订单或成交数据时，转化类指标只能算到咨询环节",
      "数据采集本身有问题时，分析结论需等数据修复后重跑"
    ]
  }
]/* @catalog:end */

    /**
     * 图标路径表，构建时从 lib/icons.mjs 内联。
     *
     * 用 lucide 的线性图标，和 Buddy 配置包里 iconFileName 的后缀同名。
     * 不用 emoji：emoji 在不同系统上字形不一，会话里那些小图标还会退化成
     * 黑白方块，和界面其他部分的细线条完全不搭。
     */
    const ICONS = /* @icons:start */{"user-round-plus":[["path",{"d":"M2 21a8 8 0 0 1 13.292-6"}],["circle",{"cx":10,"cy":8,"r":5}],["path",{"d":"M19 16v6"}],["path",{"d":"M22 19h-6"}]],"message-square-check":[["path",{"d":"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.7.7 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"}],["path",{"d":"m9 11 2 2 4-4"}]],"user-round-search":[["circle",{"cx":10,"cy":8,"r":5}],["path",{"d":"M2 21a8 8 0 0 1 10.434-7.62"}],["circle",{"cx":18,"cy":18,"r":3}],["path",{"d":"m22 22-1.9-1.9"}]],"chart-no-axes-column-increasing":[["path",{"d":"M5 21v-6"}],["path",{"d":"M12 21V9"}],["path",{"d":"M19 21V3"}]],"layout-grid":[["rect",{"width":7,"height":7,"x":3,"y":3,"rx":1}],["rect",{"width":7,"height":7,"x":14,"y":3,"rx":1}],["rect",{"width":7,"height":7,"x":14,"y":14,"rx":1}],["rect",{"width":7,"height":7,"x":3,"y":14,"rx":1}]],"sparkle":[["path",{"d":"M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"}]],"arrow-up-right":[["path",{"d":"M7 17 17 7"}],["path",{"d":"M8 7h9v9"}]],"arrow-left":[["path",{"d":"M19 12H5"}],["path",{"d":"m12 19-7-7 7-7"}]],"chart-column":[["path",{"d":"M5 21v-6"}],["path",{"d":"M12 21V9"}],["path",{"d":"M19 21V3"}]],"search":[["circle",{"cx":11,"cy":11,"r":7}],["path",{"d":"m21 21-4.3-4.3"}]],"plus":[["path",{"d":"M12 5v14"}],["path",{"d":"M5 12h14"}]],"chevron-down":[["path",{"d":"m6 9 6 6 6-6"}]],"pen-line":[["path",{"d":"M12 20h9"}],["path",{"d":"M16.376 3.622a1 1 0 0 1 3.002 3.002L7.368 18.635a2 2 0 0 1-.855.506l-2.872.838a.5.5 0 0 1-.62-.62l.838-2.872a2 2 0 0 1 .506-.854z"}]],"target":[["circle",{"cx":12,"cy":12,"r":10}],["circle",{"cx":12,"cy":12,"r":6}],["circle",{"cx":12,"cy":12,"r":2}]],"building":[["rect",{"width":16,"height":20,"x":4,"y":2,"rx":2}],["path",{"d":"M9 22v-4h6v4"}],["path",{"d":"M8 6h.01"}],["path",{"d":"M16 6h.01"}],["path",{"d":"M12 6h.01"}],["path",{"d":"M12 10h.01"}],["path",{"d":"M12 14h.01"}],["path",{"d":"M16 10h.01"}],["path",{"d":"M16 14h.01"}],["path",{"d":"M8 10h.01"}],["path",{"d":"M8 14h.01"}]],"message-square":[["path",{"d":"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.7.7 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"}]],"users":[["path",{"d":"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"}],["circle",{"cx":9,"cy":7,"r":4}],["path",{"d":"M22 21v-2a4 4 0 0 0-3-3.87"}],["path",{"d":"M16 3.13a4 4 0 0 1 0 7.75"}]],"send":[["path",{"d":"M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"}],["path",{"d":"m21.854 2.147-10.94 10.939"}]],"user-round":[["circle",{"cx":12,"cy":8,"r":5}],["path",{"d":"M20 21a8 8 0 0 0-16 0"}]]}/* @icons:end */

    /** 画一颗图标。名字查不到就不画，避免留一个空框。 */
    function Icon(props) {
      const name = props.name
      const size = props.size || 15
      const paths = ICONS[name]
      if (!paths) return null
      return h(
        'svg',
        {
          className: 'dsh-apps-svg' + (props.className ? ' ' + props.className : ''),
          width: size,
          height: size,
          viewBox: '0 0 24 24',
          fill: 'none',
          stroke: 'currentColor',
          /* 小尺寸不能沿用 1.8，线一密就糊成一坨，按视觉重量递减排 */
          strokeWidth: props.stroke || (size <= 13 ? 1.5 : 1.8),
          strokeLinecap: 'round',
          strokeLinejoin: 'round',
          'aria-hidden': 'true',
        },
        paths.map(function (p, i) {
          return h(p[0], Object.assign({ key: i }, p[1]))
        })
      )
    }

    /**
     * 界面上一律叫「工作台」。
     *
     * 不叫「应用」是因为它和「插件」在侧栏里并排，边界不清楚：
     * 插件给宿主加技术能力，工作台给业务配一套工作环境，两回事。
     * 内部标识仍沿用 app / dsh-apps，改的是给人看的字。
     */
    const WORD = '工作台'

    function readCatalog(ctx) {
      /* 若宿主确实在 client 上下文暴露了运行时清单，以它为准（支持热更新场景） */
      try {
        const fromHost = ctx.get('dsh-apps:catalog')
        if (Array.isArray(fromHost) && fromHost.length) return fromHost
      } catch (_) {}
      return CATALOG
    }

    /**
     * 会话属于哪个应用。
     *
     * 直接读会话投影里的 agentPreset：本插件的预设 id 一律是 app-<id>，
     * 所以归属由宿主自己记着，插件不需要另存 session→app 映射。
     * 非应用会话读不到 app- 前缀，返回 null。
     */
    function useSessionApp(useSessions, sessionId) {
      return useSessions(function (state) {
        if (!sessionId) return null
        const preset = state.byId[sessionId]?.projectionValues?.agentPreset
        if (typeof preset === 'string' && preset.indexOf('app-') === 0) {
          return preset.slice(4)
        }
        return null
      })
    }

    /* ---------------------------------------------------------- 样式 */

    const CSS = [
      /* 外壳 */
      '.dsh-apps-root{height:100%;overflow:auto;box-sizing:border-box;padding:0 0 56px}',
      '.dsh-apps-inner{max-width:1120px;margin:0 auto;padding:22px 40px 0;box-sizing:border-box}',

      /* 顶栏：标题 + 搜索 + 创建 */
      '.dsh-apps-top{display:flex;align-items:center;gap:14px;margin-bottom:20px}',
      '.dsh-apps-top h1{margin:0;font-size:17px;font-weight:650;letter-spacing:-.01em;white-space:nowrap}',
      '.dsh-apps-search{position:relative;margin-left:auto;flex:0 1 240px}',
      '.dsh-apps-search input{width:100%;box-sizing:border-box;font:inherit;font-size:13px;padding:7px 12px 7px 30px;border-radius:8px;border:1px solid rgba(128,128,128,.24);background:rgba(128,128,128,.06);color:inherit;outline:none;transition:border-color 120ms ease,background 120ms ease}',
      '.dsh-apps-search input:focus{border-color:rgba(128,128,128,.5);background:rgba(128,128,128,.11)}',
      '.dsh-apps-search input::placeholder{color:inherit;opacity:.42}',
      '.dsh-apps-search .mag{position:absolute;left:10px;top:50%;transform:translateY(-50%);font-size:12px;opacity:.4;pointer-events:none}',
      '.dsh-apps-new{font:inherit;font-size:13px;font-weight:560;padding:7px 14px;border-radius:8px;border:1px solid rgba(128,128,128,.2);background:rgba(128,128,128,.15);color:inherit;cursor:pointer;white-space:nowrap;transition:background 120ms ease}',
      '.dsh-apps-new:hover{background:rgba(128,128,128,.26)}',

      /* 横幅 */
      '.dsh-apps-hero{position:relative;overflow:hidden;border-radius:16px;padding:30px 34px;margin-bottom:30px;border:1px solid rgba(126,168,255,.22);background:linear-gradient(112deg,rgba(96,150,255,.16) 0%,rgba(120,170,255,.10) 42%,rgba(150,200,255,.05) 100%)}',
      '.dsh-apps-hero h2{margin:0 0 8px;font-size:23px;font-weight:660;letter-spacing:-.02em}',
      '.dsh-apps-hero p{margin:0;font-size:13px;line-height:1.6;opacity:.62;max-width:44ch}',
      '.dsh-apps-hero .art{position:absolute;right:30px;top:50%;transform:translateY(-50%);display:flex;gap:12px;align-items:center;pointer-events:none}',
      '.dsh-apps-hero .art .dsh-apps-ico{width:50px;height:50px;min-width:50px;box-shadow:0 5px 16px rgba(70,120,220,.18)}',
      '.dsh-apps-hero .art .dsh-apps-ico img{width:50px;height:50px}',
      '.dsh-apps-hero .art .dsh-apps-ico:nth-child(1){transform:translateY(-9px) rotate(-6deg)}',
      '.dsh-apps-hero .art .dsh-apps-ico:nth-child(2){transform:translateY(3px) rotate(2deg)}',
      '.dsh-apps-hero .art .dsh-apps-ico:nth-child(3){transform:translateY(-3px) rotate(7deg)}',

      /* 分区标题 + 分类筛选 */
      '.dsh-apps-secrow{display:flex;align-items:baseline;gap:14px;margin-bottom:14px}',
      '.dsh-apps-sec{font-size:13.5px;font-weight:640}',
      '.dsh-apps-chips{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap}',
      '.dsh-apps-chip{font:inherit;font-size:12px;padding:4px 10px;border-radius:8px;border:1px solid transparent;background:transparent;color:inherit;opacity:.6;cursor:pointer}',
      '.dsh-apps-chip:hover{background:rgba(128,128,128,.1);opacity:.9}',
      '.dsh-apps-chip.on{background:rgba(128,128,128,.14);opacity:1;font-weight:580}',

      /* 卡片栅格 */
      /* 卡片宽度下限 320：内容区 1040 宽时正好排三列，窗口收窄自动降到两列 */
      '.dsh-apps-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px}',
      /* 卡片：白底 + 细边，靠描边和阴影分层，不靠灰雾填色 */
      '.dsh-apps-card{position:relative;display:flex;align-items:flex-start;gap:13px;padding:15px 16px;border-radius:12px;border:1px solid rgba(128,128,128,.18);background:var(--dsw-alias-bg-layer-1,#fff);color:inherit;font:inherit;text-align:left;cursor:pointer;box-shadow:0 1px 2px rgba(0,0,0,.035);transition:border-color 140ms ease,box-shadow 140ms ease,transform 140ms ease}',
      '.dsh-apps-card:hover{border-color:rgba(128,128,128,.4);box-shadow:0 6px 18px rgba(0,0,0,.08);transform:translateY(-1px)}',
      '.dsh-apps-card:active{transform:translateY(0);box-shadow:0 1px 2px rgba(0,0,0,.04)}',
      '.dsh-apps-card:focus-visible{outline:2px solid rgba(128,128,128,.6);outline-offset:2px}',
      /* 左侧 accent 竖条，悬停时整条亮起来，给一个明确的可点信号 */
      '.dsh-apps-card::before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:2px;border-radius:0 2px 2px 0;background:currentColor;opacity:0;transition:opacity 140ms ease}',
      '.dsh-apps-card:hover::before{opacity:.28}',
      '.dsh-apps-ico{flex:0 0 auto;display:block;width:44px;height:44px;min-width:44px;border-radius:50%;font-size:20px;line-height:44px;text-align:center;overflow:hidden}',
      '.dsh-apps-ico img{display:block;width:44px;height:44px;object-fit:cover;border-radius:50%}',
      '.dsh-apps-txt{min-width:0;flex:1 1 auto}',
      '.dsh-apps-nm{display:block;font-size:13.5px;font-weight:600;letter-spacing:-.005em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
      '.dsh-apps-sm{display:block;margin-top:3px;font-size:12px;line-height:1.5;opacity:.54;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}',

      /* 右侧一列：能力标签和使用按钮都靠右，只在文字区内排，不抢正文横向空间 */
      '.dsh-apps-use{flex:0 0 auto;font:inherit;font-size:12.5px;line-height:1;padding:6px 13px;border-radius:9px;border:1px solid rgba(128,128,128,.24);background:rgba(128,128,128,.05);color:inherit;cursor:pointer;transition:background 120ms ease,border-color 120ms ease,color 120ms ease}',
      '.dsh-apps-use:hover{background:rgba(128,128,128,.16);border-color:rgba(128,128,128,.44)}',

      /* 小胶囊：卡片底部的分组词，最多两个，短词不换行。
         宽度锁在正文区里，装不下就各自省略，不会顶出卡片右边界 */
      '.dsh-apps-tags{display:flex;flex-wrap:nowrap;gap:5px;margin-top:7px;min-width:0;max-width:100%;overflow:hidden}',
      '.dsh-apps-pill{font-size:10.5px;line-height:1;padding:4px 8px;border-radius:7px;border:1px solid rgba(128,128,128,.18);background:rgba(128,128,128,.05);opacity:.7;white-space:nowrap;flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis}',

      /* 悬停提示浮层 */
      '.dsh-apps-tip{position:fixed;z-index:80;max-width:268px;padding:8px 11px;border-radius:9px;font-size:12px;line-height:1.55;pointer-events:none;background:var(--dsw-alias-bg-layer-2,#1f2329);color:var(--dsw-alias-label-primary,#fff);border:1px solid rgba(128,128,128,.22);box-shadow:0 8px 26px rgba(0,0,0,.22);opacity:0;transform:translateY(3px);transition:opacity 120ms ease,transform 120ms ease}',
      '.dsh-apps-tip.on{opacity:1;transform:translateY(0)}',
      '.dsh-apps-tip b{display:block;font-weight:620;margin-bottom:2px}',
      '.dsh-apps-tip span{opacity:.72}',
      '.dsh-apps-empty{padding:44px 0;font-size:13px;opacity:.5}',

      /* 详情 */
      '.dsh-apps-bk{font:inherit;font-size:12.5px;opacity:.55;background:none;border:none;color:inherit;cursor:pointer;padding:0;margin:0 0 18px}',
      '.dsh-apps-bk:hover{opacity:.92}',
      '.dsh-apps-dhead{display:flex;align-items:center;gap:15px;margin-bottom:20px}',
      '.dsh-apps-dhead .dsh-apps-ico{width:56px;height:56px;min-width:56px;line-height:56px}',
      '.dsh-apps-dhead .dsh-apps-ico img{width:56px;height:56px}',
      '.dsh-apps-dhead h1{margin:0;font-size:21px;font-weight:660;letter-spacing:-.02em}',
      '.dsh-apps-tg{display:inline-block;margin-top:5px;font-size:11.5px;opacity:.55;padding:1px 8px;border:1px solid rgba(128,128,128,.26);border-radius:7px}',
      '.dsh-apps-dsum{margin:0 0 8px;font-size:13px;line-height:1.7;opacity:.64;max-width:72ch}',
      '.dsh-apps-dmeta{display:inline-block;margin-left:8px;font-size:11.5px;opacity:.5}',
      '.dsh-apps-tabs{display:flex;flex-wrap:wrap;gap:7px;margin:18px 0 4px;padding-bottom:14px;border-bottom:1px solid rgba(128,128,128,.13)}',
      '.dsh-apps-tab{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:12.5px;line-height:1;padding:7px 13px;border-radius:9px;border:1px solid rgba(128,128,128,.2);background:transparent;color:inherit;cursor:pointer;opacity:.72;white-space:nowrap;transition:background 120ms ease,border-color 120ms ease,opacity 120ms ease}',
      '.dsh-apps-tab:hover{background:rgba(128,128,128,.1);opacity:1}',
      '.dsh-apps-tab.on{background:rgba(128,128,128,.14);border-color:rgba(128,128,128,.4);opacity:1;font-weight:580}',
      '.dsh-apps-tab .gl{font-size:12px;line-height:1;flex:0 0 auto}',
      '.dsh-apps-tab span:last-child{white-space:nowrap}',
      '.dsh-apps-scene{display:block}',
      '.dsh-apps-g{display:flex;align-items:center;gap:6px;font-size:12px;font-weight:640;opacity:.45;letter-spacing:.07em;margin:26px 0 11px}',
      '.dsh-apps-g .gl{font-size:12px;line-height:1;letter-spacing:0}',
      '.dsh-apps-st{display:flex;flex-wrap:wrap;gap:8px}',
      '.dsh-apps-s{display:inline-flex;align-items:center;gap:7px;font:inherit;font-size:12.5px;line-height:1;padding:7px 12px;border-radius:9px;border:1px solid rgba(128,128,128,.24);background:rgba(128,128,128,.04);color:inherit;cursor:pointer;transition:background 120ms ease,border-color 120ms ease}',
      '.dsh-apps-s:hover{background:rgba(128,128,128,.13);border-color:rgba(128,128,128,.42)}',
      '.dsh-apps-s .gl{font-size:13px;line-height:1;flex:0 0 auto}',
      '.dsh-apps-s .ar{font-size:10.5px;opacity:.38}',

      /* 会话输入框上方的应用标签栏 */
      '.dsh-apps-dock{display:flex;flex-direction:column;gap:8px;padding:0 2px 10px;font-size:12.5px}',
      /* 行高固定，避免两态切换时整条微微跳一下 */
      '.dsh-apps-dockrow{display:flex;align-items:center;gap:8px;min-width:0;height:33px}',
      /* 胶囊排一行不换行，超出后横向滚动。两侧各留 1px 内距，避免第一/最后一个的描边被裁掉 */
      '.dsh-apps-docklist{display:flex;align-items:center;gap:8px;flex:1 1 auto;min-width:0;overflow-x:auto;overflow-y:hidden;padding:1px;scrollbar-width:none}',
      '.dsh-apps-docklist::-webkit-scrollbar{display:none}',
      '.dsh-apps-dockpill{display:inline-flex;align-items:center;gap:6px;flex:0 0 auto;box-sizing:border-box;height:31px;font:inherit;font-size:12.5px;line-height:1;padding:0 13px;border-radius:9px;border:1px solid rgba(128,128,128,.22);background:rgba(128,128,128,.045);color:inherit;cursor:pointer;white-space:nowrap;transition:background 120ms ease,border-color 120ms ease,transform 120ms ease}',
      '.dsh-apps-dockpill:hover{background:rgba(128,128,128,.14);border-color:rgba(128,128,128,.42)}',
      '.dsh-apps-dockpill:active{transform:scale(.985)}',
      '.dsh-apps-dockpill .gl{font-size:12.5px;line-height:1;flex:0 0 auto}',
      '.dsh-apps-dockpill .tx{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}',
      /* 横向滚动的右端渐隐，暗示后面还有内容 */
      '.dsh-apps-dockwrap{position:relative;display:flex;align-items:center;flex:1 1 auto;min-width:0}',
      '.dsh-apps-dockwrap::after{content:"";position:absolute;right:0;top:0;bottom:0;width:34px;pointer-events:none;background:linear-gradient(to right,transparent,var(--dsw-alias-bg-layer-1,#fff))}',
      '.dsh-apps-dockwrap.dsh-apps-scrollend::after{opacity:0}',

      /* 点中的那颗胶囊 */
      '.dsh-apps-dockpill.on{background:rgba(128,128,128,.16);border-color:rgba(128,128,128,.5)}',
      /* 展开态的左侧返回键：把当前场景名做成可点的一颗，点了回到场景列表 */
      '.dsh-apps-back{display:inline-flex;align-items:center;gap:5px;flex:0 0 auto;box-sizing:border-box;height:31px;font:inherit;font-size:12.5px;line-height:1;padding:0 11px 0 9px;border-radius:9px;border:1px solid rgba(128,128,128,.2);background:rgba(128,128,128,.08);color:inherit;cursor:pointer;white-space:nowrap;transition:background 120ms ease,border-color 120ms ease}',
      '.dsh-apps-back:hover{background:rgba(128,128,128,.16);border-color:rgba(128,128,128,.4)}',
      '.dsh-apps-back .ar{font-size:11px;opacity:.55}',
      '.dsh-apps-back .tx{max-width:96px;overflow:hidden;text-overflow:ellipsis}',
      /* 两态共用一行高度，切换时不跳 */
      '.dsh-apps-dock-open .dsh-apps-docklist{padding-top:0}',

      '.dsh-apps-dock-open .dsh-apps-docklist{padding-top:0}',

      /* 输入框下方的相关提问与常见问题 */
      '.dsh-apps-below{display:flex;flex-direction:column;gap:7px;padding:9px 2px 2px;font-size:12px;max-width:100%}',
      '.dsh-apps-below .dsh-apps-guide{margin:0;padding:9px 11px 10px;border-radius:10px}',
      '.dsh-apps-below .dsh-apps-guidehd{margin-bottom:7px;font-size:11px}',
      '.dsh-apps-below .dsh-apps-faq{padding:0}',

      /* 场景提问引导：胶囊下方摊开同组提问 */
      '.dsh-apps-guide{margin:2px 0 0;padding:10px 12px 11px;border-radius:11px;background:rgba(128,128,128,.05);border:1px solid rgba(128,128,128,.13)}',
      '.dsh-apps-guidehd{display:flex;align-items:center;gap:6px;font-size:11.5px;opacity:.55;margin-bottom:8px}',
      '.dsh-apps-guidedot{width:5px;height:5px;border-radius:50%;background:currentColor;flex:0 0 auto;opacity:.8}',
      '.dsh-apps-guidelist{display:flex;flex-wrap:wrap;gap:7px}',
      '.dsh-apps-guideitem{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:12px;line-height:1;padding:6px 11px;border-radius:8px;border:1px solid rgba(128,128,128,.2);background:var(--dsw-alias-bg-layer-1,#fff);color:inherit;cursor:pointer;transition:background 120ms ease,border-color 120ms ease}',
      '.dsh-apps-guideitem:hover{background:rgba(128,128,128,.12);border-color:rgba(128,128,128,.4)}',
      '.dsh-apps-guideitem .gl{font-size:12px;line-height:1;flex:0 0 auto}',
      '.dsh-apps-guideitem .tx{white-space:nowrap}',
      '.dsh-apps-guideitem .ar{font-size:10px;opacity:.35;margin-left:1px}',

      /* 输入框下方的常见问题 */
      '.dsh-apps-faq{padding:8px 2px 0;font-size:12px}',
      '.dsh-apps-faqtg{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:11.5px;line-height:1;padding:5px 10px;border-radius:8px;border:1px solid transparent;background:transparent;color:inherit;opacity:.52;cursor:pointer;transition:opacity 120ms ease,background 120ms ease}',
      '.dsh-apps-faqtg:hover{opacity:.85;background:rgba(128,128,128,.09)}',
      '.dsh-apps-faqtg.on{opacity:.85}',
      '.dsh-apps-faqtg .q{display:inline-flex;align-items:center;justify-content:center;width:13px;height:13px;border-radius:50%;border:1px solid currentColor;font-size:9px;line-height:1;flex:0 0 auto}',
      '.dsh-apps-faqtg .cv{font-size:9px;opacity:.7;margin-left:-1px}',
      '.dsh-apps-faqlist{display:flex;flex-wrap:wrap;gap:7px;margin:9px 0 1px}',
      '.dsh-apps-faqitem{display:inline-flex;align-items:center;gap:5px;font:inherit;font-size:12px;line-height:1;padding:6px 11px;border-radius:8px;border:1px solid rgba(128,128,128,.2);background:transparent;color:inherit;cursor:pointer;opacity:.8;transition:background 120ms ease,border-color 120ms ease,opacity 120ms ease}',
      '.dsh-apps-faqitem:hover{background:rgba(128,128,128,.1);border-color:rgba(128,128,128,.38);opacity:1}',
      '.dsh-apps-faqitem .tx{white-space:nowrap}',
      '.dsh-apps-faqitem .ar{font-size:10px;opacity:.32}',

      '.dsh-apps-pn{margin-top:26px;padding:16px 19px;border-radius:12px;background:rgba(128,128,128,.06);font-size:12.5px;line-height:1.75;max-width:760px}',
      '.dsh-apps-pn>b{font-weight:640;opacity:.9}',
      '.dsh-apps-ul{margin:9px 0 0;padding-left:18px;font-size:12.5px;line-height:1.85;opacity:.66}',

      /* 配置组成：技能 / 连接器 / 提示词，左标签右内容 */
      '.dsh-apps-cfg{margin-top:11px;display:flex;flex-direction:column;gap:13px}',
      '.dsh-apps-cfgrow{display:flex;gap:12px;align-items:flex-start}',
      '.dsh-apps-cfgrow .k{flex:0 0 auto;width:44px;font-size:11.5px;opacity:.45;padding-top:3px}',
      '.dsh-apps-cfgrow .v{flex:1 1 auto;min-width:0;display:flex;flex-wrap:wrap;gap:6px}',
      '.dsh-apps-cfgtag{font-size:11px;line-height:1;padding:5px 9px;border-radius:7px;border:1px solid rgba(128,128,128,.2);background:rgba(128,128,128,.06);opacity:.78;white-space:nowrap}',
      '.dsh-apps-cfgtext{font-size:12px;line-height:1.7;opacity:.62}',
      '.dsh-apps-msg{padding:60px 0;text-align:center;font-size:13px;opacity:.5}',

      /* 新增应用面板 */
      '.dsh-apps-mask{position:fixed;inset:0;z-index:60;display:flex;align-items:center;justify-content:center;padding:24px;box-sizing:border-box;background:rgba(20,22,28,.42);backdrop-filter:blur(2px)}',
      '.dsh-apps-dlg{width:100%;max-width:620px;max-height:86vh;overflow:auto;box-sizing:border-box;padding:24px 26px;border-radius:16px;background:var(--dsw-alias-bg-layer-1,#fff);color:var(--dsw-alias-label-primary,inherit);box-shadow:0 18px 56px rgba(0,0,0,.24)}',
      '.dsh-apps-dlg h3{margin:0 0 6px;font-size:16px;font-weight:660}',
      /* 创建方式切换 */
      '.dsh-apps-dtabs{display:flex;gap:6px;margin:14px 0 16px}',
      '.dsh-apps-dtab{font:inherit;font-size:12.5px;line-height:1;padding:7px 13px;border-radius:8px;border:1px solid rgba(128,128,128,.2);background:transparent;color:inherit;cursor:pointer;opacity:.66;transition:background 120ms ease,border-color 120ms ease,opacity 120ms ease}',
      '.dsh-apps-dtab:hover{opacity:.92;background:rgba(128,128,128,.08)}',
      '.dsh-apps-dtab.on{opacity:1;font-weight:580;background:rgba(128,128,128,.14);border-color:rgba(128,128,128,.4)}',
      '.dsh-apps-quote{margin:0 0 4px;padding:11px 13px 12px;border-radius:10px;border:1px solid rgba(128,128,128,.15);background:rgba(128,128,128,.04)}',
      '.dsh-apps-quote .hd{font-size:11.5px;opacity:.5;margin-bottom:8px}',
      '.dsh-apps-code-s{max-height:200px;font-size:11px;background:rgba(128,128,128,.07)}',
      '.dsh-apps-dlg p{margin:0 0 16px;font-size:12.5px;line-height:1.7;opacity:.62}',
      '.dsh-apps-ol{margin:0 0 16px;padding-left:20px;font-size:12.5px;line-height:2;opacity:.78}',
      '.dsh-apps-ol code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;padding:1px 5px;border-radius:4px;background:rgba(128,128,128,.15)}',
      '.dsh-apps-code{margin:0;padding:14px 16px;border-radius:10px;background:rgba(128,128,128,.1);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;line-height:1.75;overflow:auto;max-height:260px;white-space:pre}',
      '.dsh-apps-dlgbar{display:flex;gap:9px;justify-content:flex-end;margin-top:18px}',
      /* 表单比弹窗高，操作条贴住底边，不然要滚到底才看得见保存 */
      '.dsh-apps-foot{position:sticky;bottom:-24px;z-index:1;margin:18px -26px -24px;padding:13px 26px;background:var(--dsw-alias-bg-layer-1,#fff);border-top:1px solid rgba(128,128,128,.14)}',
      '.dsh-apps-ghost{font:inherit;font-size:13px;padding:7px 15px;border-radius:8px;border:1px solid rgba(128,128,128,.26);background:transparent;color:inherit;cursor:pointer}',
      '.dsh-apps-ghost:hover{background:rgba(128,128,128,.1)}',
      '.dsh-apps-primary{font:inherit;font-size:13px;font-weight:580;padding:7px 15px;border-radius:8px;border:1px solid transparent;background:#2468e8;color:#fff;cursor:pointer}',
      '.dsh-apps-primary:hover{background:#1d5ad2}',
      '.dsh-apps-primary:disabled{background:rgba(128,128,128,.3);cursor:not-allowed}',
      /* 表单 */
      '.dsh-apps-form{display:grid;gap:14px}',
      '.dsh-apps-field{display:grid;gap:5px}',
      '.dsh-apps-field > label{font-size:12px;font-weight:560;opacity:.82}',
      '.dsh-apps-field > label .req{color:#d9342b;margin-left:2px}',
      '.dsh-apps-field > .hint{font-size:11.5px;line-height:1.6;opacity:.5}',
      '.dsh-apps-input,.dsh-apps-area{font:inherit;font-size:12.5px;line-height:1.65;padding:8px 11px;border-radius:8px;border:1px solid rgba(128,128,128,.26);background:transparent;color:inherit;width:100%;box-sizing:border-box}',
      '.dsh-apps-input:focus,.dsh-apps-area:focus{outline:none;border-color:#2468e8}',
      '.dsh-apps-area{resize:vertical;min-height:64px;font-family:inherit}',
      '.dsh-apps-row{display:grid;grid-template-columns:1fr 1fr;gap:12px}',
      '.dsh-apps-err{font-size:11.5px;line-height:1.6;color:#d9342b}',
      '.dsh-apps-tools{display:flex;gap:8px;flex-wrap:wrap}',
      '.dsh-apps-tool{display:flex;align-items:center;gap:5px;font-size:12px;padding:5px 10px;border-radius:7px;border:1px solid rgba(128,128,128,.26);cursor:pointer}',
      '.dsh-apps-tool.on{border-color:#2468e8;background:rgba(36,104,232,.1)}',
      '.dsh-apps-tool input{margin:0}',
      '.dsh-apps-banner{font-size:12px;line-height:1.65;padding:9px 12px;border-radius:8px;margin-bottom:14px}',
      '.dsh-apps-banner.ok{background:rgba(31,158,90,.12);color:#1a7f4b}',
      '.dsh-apps-banner.bad{background:rgba(217,52,43,.1);color:#c02a22}',
    ].join('\n')

    /** 新增应用的 JSON 模板，供「+ 创建」面板复制。 */
    const APP_TEMPLATE = JSON.stringify(
      {
        id: 'my-workspace',
        name: '我的工作台',
        tag: '分组名',
        summary: '一句话说清这个工作台替谁解决什么问题。',
        persona: '你是……助手。先给结论，再给动作。缺数据时说清是权限、未开通还是未采集。',
        category: '分类名',
        order: 9,
        featured: false,
        icon: 'layout-grid',
        accent: '#2468e8',
        skills: ['技能名一'],
        connectors: ['连接器名一'],
        tools: ['fs', 'skill'],
        cardTags: ['短标签一', '短标签二'],
        starters: [
          {
            group: '常用',
            label: '第一个引导提问',
            prompt: '完整的提示词，写清范围、口径和要什么输出，不要只写一个功能名。',
          },
        ],
        capabilities: ['能做什么一', '能做什么二'],
        limits: ['边界一'],
      },
      null,
      2
    )

    /** accent 色按透明度生成底色，深浅主题都能用。 */
    function icoStyle(accent) {
      const a = accent || '#2468e8'
      return {
        background: 'color-mix(in srgb, ' + a + ' 14%, transparent)',
        color: a,
      }
    }

    /** 应用头像：有图用图，没图退回 emoji。 */
    function Avatar(props) {
      const app = props.app
      const size = props.size
      const style = size ? { width: size, height: size } : null
      if (app.avatar) {
        return h(
          'span',
          { className: 'dsh-apps-ico', style: style, 'aria-hidden': 'true' },
          h('img', { src: app.avatar, alt: '', draggable: 'false' })
        )
      }
      return h(
        'span',
        { className: 'dsh-apps-ico', style: Object.assign({}, icoStyle(app.accent), style), 'aria-hidden': 'true' },
        app.icon
      )
    }

    /* -------------------------------------------------- 新增应用面板 */

    /**
     * 对话式创建用的提示词。
     *
     * 用户不用自己写 JSON：把需求讲清楚，助手按这个模板产出可直接粘贴的定义。
     * 提示词里把字段约束写死，是因为 JSON 少了键会让 build 直接崩，与其事后排错
     * 不如让生成阶段就对齐。
     */
    const TALK_PROMPT = [
      '帮我在 dsh-apps 里新建一个工作台。请先问我四个问题：',
      '1. 这个工作台替谁解决什么问题；',
      '2. 用户进来第一句最想问什么（给我 6 到 10 条真实会说的话，不要功能名）；',
      '3. 它需要哪些技能、要连哪些数据源；',
      '4. 它该用什么样的人设和口径（比如先说结论还是先给名单、缺数据时怎么讲）。',
      '',
      '问完就按下面的 JSON 结构输出一份完整定义，放在一个代码块里，不要夹解释：',
      '',
      APP_TEMPLATE,
      '',
      '要求：',
      '- id 用小写英文加连字符，不能和已有工作台重名；',
      '- prompt 写人设与口径，不写具体任务，具体任务交给 starters；',
      '- starters 里每条 prompt 都要能独立成立，写清范围、时间和口径，不要写"帮我看看"这种空话；',
      '- skills 和 connectors 写清楚依赖什么，没有就留空数组，不要凑数；',
      '- cardTags 给两个四字以内的短词，卡片上只放这两颗，长了会挤；',
      '- 缺数据时该怎么说明，写进 limits，不要假装能查到；',
      '- 不要编造我们的业务数据。',
      '',
      '输出后告诉我怎么落盘：把这段 JSON 加到 apps/registry.json，再跑 npm run build。',
    ].join('\n')

    /**
     * 表单填完后的保存入口。
     *
     * 浏览器里没有写盘能力，所以把定义 POST 回 host 的本地路由，
     * 由 host 校验后落到清单目录。
     */
    function saveApp(app) {
      return window
        .fetch('/dsh-apps/save', {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ app: app }),
        })
        .then(function (r) {
          return r.json().then(function (j) {
            return { status: r.status, body: j }
          })
        })
        .catch(function (e) {
          return { status: 0, body: { ok: false, message: '保存接口不可用：' + e.message } }
        })
    }

    /** 表单里那几个必填与长度约束，与 host 的 validateApp 保持一致。 */
    const FIELD_RULES = {
      id: { re: /^[a-z0-9]+(?:-[a-z0-9]+)*$/, msg: '只能小写字母、数字和连字符，例如 customer-ops' },
      name: { min: 2, max: 20 },
      tag: { min: 2, max: 8 },
      summary: { min: 8, max: 60 },
      persona: { min: 10 },
    }

    function fieldError(key, value) {
      const v = String(value ?? '').trim()
      const r = FIELD_RULES[key]
      if (!r) return ''
      if (v.length === 0) return '必填'
      if (r.re && !r.re.test(v)) return r.msg
      if (r.min && v.length < r.min) return '至少 ' + r.min + ' 个字'
      if (r.max && v.length > r.max) return '最多 ' + r.max + ' 个字，现在 ' + v.length
      return ''
    }

    /**
     * 新建工作台的表单。
     *
     * 只收做出可用工作台真正必要的那几样：身份、人设、引导提问。
     * 技能、连接器、图标这些留到用户自己要时再补，一上来摊二十个字段
     * 没人愿意填。
     */
    function NewAppForm(props) {
      const onClose = props.onClose

      const s = react.useState({
        id: '',
        name: '',
        tag: '',
        summary: '',
        persona: '',
        tools: ['fs', 'skill'],
        starters: [{ label: '', prompt: '' }],
      })
      const form = s[0]
      const setForm = s[1]

      const rs = react.useState(null)
      const result = rs[0]
      const setResult = rs[1]

      const busyS = react.useState(false)
      const busy = busyS[0]
      const setBusy = busyS[1]

      /* 刚打开的表单不该满屏报错，碰过的字段和按过保存的才提示 */
      const touchedS = react.useState({})
      const touched = touchedS[0]
      const setTouched = touchedS[1]

      const allS = react.useState(false)
      const showAll = allS[0]
      const setShowAll = allS[1]

      function markTouched(key) {
        setTouched(function (prev) {
          if (prev[key]) return prev
          return Object.assign({}, prev, { [key]: true })
        })
      }

      function patch(key, value) {
        setForm(function (prev) {
          const next = Object.assign({}, prev)
          next[key] = value
          return next
        })
        markTouched(key)
        setResult(null)
      }

      function patchStarter(i, key, value) {
        setForm(function (prev) {
          const next = Object.assign({}, prev)
          next.starters = prev.starters.map(function (q, idx) {
            return idx === i ? Object.assign({}, q, { [key]: value }) : q
          })
          return next
        })
        setResult(null)
      }

      function addStarter() {
        setForm(function (prev) {
          return Object.assign({}, prev, { starters: prev.starters.concat([{ label: '', prompt: '' }]) })
        })
        setResult(null)
      }

      function removeStarter(i) {
        setForm(function (prev) {
          return Object.assign({}, prev, {
            starters: prev.starters.filter(function (_, idx) { return idx !== i }),
          })
        })
        setResult(null)
      }

      function toggleTool(name) {
        setForm(function (prev) {
          const has = prev.tools.indexOf(name) >= 0
          /* fs 与 skill 是基础能力，不允许全部关掉，否则工作台打开什么也做不了 */
          if (has && prev.tools.length === 1) return prev
          return Object.assign({}, prev, {
            tools: has
              ? prev.tools.filter(function (t) { return t !== name })
              : prev.tools.concat([name]),
          })
        })
        setResult(null)
      }

      const errors = {
        id: fieldError('id', form.id),
        name: fieldError('name', form.name),
        tag: fieldError('tag', form.tag),
        summary: fieldError('summary', form.summary),
        persona: fieldError('persona', form.persona),
      }

      /* 引导提问至少要有一条填完整，否则建出来是个空工作台 */
      const usableStarters = form.starters.filter(function (q) {
        return String(q.label || '').trim().length >= 2 && String(q.prompt || '').trim().length >= 10
      })
      const starterError = usableStarters.length === 0 ? '至少填一条完整的引导提问' : ''

      const invalid = Object.keys(errors).some(function (k) { return errors[k] }) || starterError

      /* 什么时候把错误显示出来：碰过这个字段，或者按过保存 */
      function shown(key) {
        return showAll || touched[key] ? errors[key] : ''
      }
      const starterShown = showAll || touched.starters ? starterError : ''

      function submit() {
        setShowAll(true)
        if (invalid || busy) return
        setBusy(true)
        setResult(null)

        const app = {
          id: form.id.trim(),
          name: form.name.trim(),
          tag: form.tag.trim(),
          summary: form.summary.trim(),
          persona: form.persona.trim(),
          tools: form.tools,
          starters: usableStarters.map(function (q) {
            return { label: q.label.trim(), prompt: q.prompt.trim() }
          }),
        }

        saveApp(app).then(function (r) {
          setBusy(false)
          setResult(r)
          if (r.status === 200 && r.body && r.body.ok) {
            setForm({
              id: '', name: '', tag: '', summary: '', persona: '',
              tools: ['fs', 'skill'], starters: [{ label: '', prompt: '' }],
            })
            setTouched({})
            setShowAll(false)
          }
        })
      }

      function field(key, label, placeholder, opts) {
        const o = opts || {}
        const err = shown(key)
        return h('div', { className: 'dsh-apps-field' },
          h('label', { htmlFor: 'na-' + key }, label, o.required ? h('span', { className: 'req' }, '*') : null),
          h(o.multiline ? 'textarea' : 'input', {
            id: 'na-' + key,
            className: o.multiline ? 'dsh-apps-area' : 'dsh-apps-input',
            'data-field': key,
            value: form[key],
            placeholder: placeholder,
            rows: o.multiline ? (o.rows || 3) : undefined,
            onInput: function (e) { patch(key, e.target.value) },
            onBlur: function () { markTouched(key) },
          }),
          o.hint && !err ? h('span', { className: 'hint' }, o.hint) : null,
          err ? h('span', { className: 'dsh-apps-err', 'data-err': key }, err) : null
        )
      }

      return h('div', null,
        result
          ? h('div', { className: 'dsh-apps-banner ' + (result.status === 200 ? 'ok' : 'bad'), 'data-save-result': result.status },
              result.body && result.body.message ? result.body.message : (result.status === 200 ? '已保存' : '保存失败'))
          : null,

        h('div', { className: 'dsh-apps-form' },
          field('id', '工作台标识', 'customer-ops', { required: true, hint: '英文小写，用于预设 id 和存档文件名，建好之后不要改' }),
          h('div', { className: 'dsh-apps-row' },
            field('name', '名称', '客户运营', { required: true }),
            field('tag', '分组', '私域运营', { required: true })
          ),
          field('summary', '一句话说明', '替谁解决什么问题', { required: true, hint: '显示在卡片上，40 字以内最舒服' }),
          field('persona', '人设与口径', '你是……助手。先给结论再展开。取不到数据时说清是权限、未开通还是未采集。', { required: true, multiline: true, rows: 4, hint: '定语气和判断标准，不写具体任务' }),

          h('div', { className: 'dsh-apps-field' },
            h('label', null, '能力'),
            h('div', { className: 'dsh-apps-tools' },
              [['fs', '读写文件'], ['skill', '调用技能'], ['bash', '执行命令']].map(function (pair) {
                const on = form.tools.indexOf(pair[0]) >= 0
                return h('label', { className: 'dsh-apps-tool' + (on ? ' on' : ''), 'data-tool': pair[0] },
                  h('input', {
                    type: 'checkbox',
                    checked: on,
                    onChange: function () { toggleTool(pair[0]) },
                  }),
                  pair[1])
              })
            ),
            h('span', { className: 'hint' }, '内容类工作台不要开执行命令')
          ),

          h('div', { className: 'dsh-apps-field' },
            h('label', null, '引导提问', h('span', { className: 'req' }, '*')),
            h('span', { className: 'hint' }, '进来第一句会点什么。写用户真会说的话，不要写功能名'),
            form.starters.map(function (q, i) {
              return h('div', { key: i, style: { display: 'grid', gap: '6px', marginTop: '8px', paddingTop: i ? '10px' : '0', borderTop: i ? '1px solid rgba(128,128,128,.14)' : 'none' } },
                h('input', {
                  className: 'dsh-apps-input',
                  'data-starter-label': i,
                  value: q.label,
                  placeholder: '点开会发出去的那句话',
                  onInput: function (e) { patchStarter(i, 'label', e.target.value) },
                  onBlur: function () { markTouched('starters') },
                }),
                h('textarea', {
                  className: 'dsh-apps-area',
                  'data-starter-prompt': i,
                  rows: 2,
                  value: q.prompt,
                  placeholder: '实际发给模型的完整提问，写清范围、口径和要什么输出',
                  onInput: function (e) { patchStarter(i, 'prompt', e.target.value) },
                  onBlur: function () { markTouched('starters') },
                }),
                form.starters.length > 1
                  ? h('button', {
                      type: 'button',
                      className: 'dsh-apps-ghost',
                      style: { justifySelf: 'start', fontSize: '11.5px', padding: '4px 10px' },
                      onClick: function () { removeStarter(i) },
                    }, '删掉这条')
                  : null
              )
            }),
            h('button', {
              type: 'button',
              className: 'dsh-apps-ghost',
              style: { justifySelf: 'start', marginTop: '8px', fontSize: '11.5px', padding: '5px 11px' },
              'data-add-starter': '1',
              onClick: addStarter,
            }, '+ 再加一条'),
            starterShown ? h('span', { className: 'dsh-apps-err', 'data-err': 'starters' }, starterShown) : null
          )
        ),

        h('div', { className: 'dsh-apps-dlgbar dsh-apps-foot' },
          h('button', { type: 'button', className: 'dsh-apps-ghost', onClick: onClose }, '取消'),
          h('button', {
            type: 'button',
            className: 'dsh-apps-primary',
            'data-save': '1',
            /* 按钮不按 invalid 灰掉：灰着点不动，用户不知道为什么存不了 */
            disabled: busy,
            onClick: submit,
          }, busy ? '保存中…' : '保存工作台')
        )
      )
    }

    function NewAppDialog(props) {
      const onClose = props.onClose
      const ctx = props.ctx

      const tabState = react.useState('form')
      const tab = tabState[0]
      const setTab = tabState[1]

      const cs = react.useState(false)
      const copied = cs[0]
      const setCopied = cs[1]

      /* 对话创建：起一个普通会话，把提示词带进去，剩下的交给助手 */
      function startTalk() {
        const workspace = ctx && ctx.get('uiWorkspace')
        if (!workspace || typeof workspace.startSession !== 'function') {
          window.console.warn('[dsh-apps] uiWorkspace 不可用，无法新建会话')
          return
        }
        workspace.startSession(undefined, {
          prompt: TALK_PROMPT,
          whenDraftExists: 'replace',
        })
        onClose()
      }

      function copy(text) {
        try {
          navigator.clipboard.writeText(text)
          setCopied(true)
          setTimeout(function () { setCopied(false) }, 1800)
        } catch (_) {
          window.console.warn('[dsh-apps] 剪贴板不可用')
        }
      }

      let body
      if (tab === 'form') {
        body = h(NewAppForm, { onClose: onClose })
      } else if (tab === 'talk') {
        body = [
            h('p', null, '不用写 JSON。描述你想做什么，助手会问清关键信息，再给你一份能直接落盘的定义。'),
            h('ol', { className: 'dsh-apps-ol' },
              h('li', null, '点下面的按钮，会新开一个会话，提示词已经写好在输入框里'),
              h('li', null, '回答助手问的几个问题'),
              h('li', null, '把助手给出的 JSON 加到 ', h('code', null, 'apps/registry.json'), '，跑 ', h('code', null, 'npm run build'), '，重启 dsh')
            ),
            h('div', { className: 'dsh-apps-quote' },
              h('div', { className: 'hd' }, '会话里会带上这段提示词'),
              h('pre', { className: 'dsh-apps-code dsh-apps-code-s' }, TALK_PROMPT)
            ),
            h('div', { className: 'dsh-apps-dlgbar' },
              h('button', { type: 'button', className: 'dsh-apps-ghost', onClick: function () { copy(TALK_PROMPT) } },
                copied ? '已复制' : '复制提示词'),
              h('button', { type: 'button', className: 'dsh-apps-primary', onClick: startTalk }, '去对话里创建')
            ),
          ]
      } else {
        body = [
            h('p', null, '一个' + WORD + '是一份 JSON 定义。加一条就多一张卡片，同时自动生成对应的会话预设。'),
            h('ol', { className: 'dsh-apps-ol' },
              h('li', null, '把下面的模板粘贴到 ', h('code', null, 'apps/registry.json'), ' 的 ', h('code', null, 'apps'), ' 数组末尾，改成你的内容'),
              h('li', null, '在插件目录执行 ', h('code', null, 'npm run build'), '，重新内联清单并生成预设行'),
              h('li', null, '完全重启 dsh，新' + WORD + '出现在列表里')
            ),
            h('pre', { className: 'dsh-apps-code' }, APP_TEMPLATE),
            h('div', { className: 'dsh-apps-dlgbar' },
              h('button', { type: 'button', className: 'dsh-apps-ghost', onClick: function () { copy(APP_TEMPLATE) } },
                copied ? '已复制' : '复制模板'),
              h('button', { type: 'button', className: 'dsh-apps-primary', onClick: onClose }, '知道了')
            ),
          ]
      }

      return h(
        'div',
        { className: 'dsh-apps-mask', onClick: onClose },
        h(
          'div',
          {
            className: 'dsh-apps-dlg',
            role: 'dialog',
            'aria-modal': 'true',
            'aria-label': '新增' + WORD,
            onClick: function (e) { e.stopPropagation() },
          },
          h('h3', null, '新增一个' + WORD),
          h('div', { className: 'dsh-apps-dtabs' },
            h('button', {
              type: 'button',
              className: 'dsh-apps-dtab' + (tab === 'form' ? ' on' : ''),
              'data-newtab': 'form',
              onClick: function () { setTab('form') },
            }, '填写表单'),
            h('button', {
              type: 'button',
              className: 'dsh-apps-dtab' + (tab === 'talk' ? ' on' : ''),
              'data-newtab': 'talk',
              onClick: function () { setTab('talk') },
            }, '对话创建'),
            h('button', {
              type: 'button',
              className: 'dsh-apps-dtab' + (tab === 'json' ? ' on' : ''),
              'data-newtab': 'json',
              onClick: function () { setTab('json') },
            }, '粘贴 JSON')
          ),
          body
        )
      )
    }

    /* ---------------------------------------------------- 悬停提示 */

    /**
     * 极简 tooltip：跟着鼠标定位，挂到 body 上，避免被卡片栅格裁掉。
     * 不用 title 属性是因为宿主原生提示延迟长、样式不可控。
     */
    function useTip() {
      const st = react.useState(null)
      const tip = st[0]
      const setTip = st[1]

      react.useEffect(function () {
        if (!tip) return
        function hide() { setTip(null) }
        window.addEventListener('scroll', hide, true)
        return function () { window.removeEventListener('scroll', hide, true) }
      }, [tip])

      const node = tip
        ? h(
            'div',
            {
              className: 'dsh-apps-tip on',
              style: {
                left: Math.min(tip.x + 12, window.innerWidth - 284) + 'px',
                top: tip.y + 16 + 'px',
              },
              role: 'tooltip',
            },
            tip.title ? h('b', null, tip.title) : null,
            h('span', null, tip.text)
          )
        : null

      return {
        show: function (e, title, text) {
          setTip({ x: e.clientX, y: e.clientY, title: title, text: text })
        },
        hide: function () { setTip(null) },
        node: node,
      }
    }

    /* ------------------------------------------------------ 卡片 */

    function AppCard(props) {
      const app = props.app
      const onOpen = props.onOpen
      const onTip = props.onTip
      const onTipEnd = props.onTipEnd

      /* 卡片底部只放两个短标签。
         优先用 registry 里显式配的 cardTags；没配才从 capabilities 取冒号前那段。
         不在渲染层按字数硬切——切出来会缺主语，只剩「按客户」这种半句话。 */
      const source = (app.cardTags && app.cardTags.length)
        ? app.cardTags
        : (app.capabilities || []).map(function (c) { return String(c || '').split(/[:：]/)[0].trim() })
      const pills = source.slice(0, 2).filter(Boolean)

      return h(
        'div',
        {
          className: 'dsh-apps-card',
          'data-app-id': app.id,
          role: 'button',
          tabIndex: 0,
          onClick: function () { onOpen(app) },
          onKeyDown: function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpen(app) }
          },
          onMouseMove: function (e) {
            onTip(e, app.name, app.summary)
          },
          onMouseLeave: function () { onTipEnd() },
        },
        h(Avatar, { app: app }),
        h('span', { className: 'dsh-apps-txt' },
          h('span', { className: 'dsh-apps-nm' }, app.name),
          h('span', { className: 'dsh-apps-sm' }, app.summary),
          pills.length
            ? h('span', { className: 'dsh-apps-tags' },
                pills.map(function (t, i) {
                  return h('span', { key: i, className: 'dsh-apps-pill' }, t)
                })
              )
            : null
        ),
        h('button', {
          type: 'button',
          className: 'dsh-apps-use',
          title: app.starters.length + ' 个入口，点击看全部',
          onClick: function (e) { e.stopPropagation(); onOpen(app) },
        }, '使用')
      )
    }

    /* ------------------------------------------------------ 列表页 */

    function AppList(props) {
      const apps = props.apps
      const onOpen = props.onOpen
      const ctx = props.ctx
      const qs = react.useState('')
      const q = qs[0]
      const setQ = qs[1]
      const cs = react.useState('全部')
      const cat = cs[0]
      const setCat = cs[1]
      const ds = react.useState(false)
      const showNew = ds[0]
      const setShowNew = ds[1]
      const tip = useTip()

      const cats = react.useMemo(function () {
        const out = []
        for (const a of apps) {
          const c = a.category || '其他'
          if (out.indexOf(c) < 0) out.push(c)
        }
        return out
      }, [apps])

      const shown = apps.filter(function (a) {
        if (cat !== '全部' && (a.category || '其他') !== cat) return false
        if (!q.trim()) return true
        const k = q.trim().toLowerCase()
        return (a.name + ' ' + a.summary + ' ' + (a.tag || '') + ' ' + (a.category || ''))
          .toLowerCase()
          .indexOf(k) >= 0
      })

      return h(
        'div',
        { className: 'dsh-apps-inner' },

        /* 顶栏 */
        h('div', { className: 'dsh-apps-top' },
          h('h1', null, WORD),
          h('div', { className: 'dsh-apps-search' },
            h('span', { className: 'mag', 'aria-hidden': 'true' }, '⌕'),
            h('input', {
              type: 'search',
              value: q,
              placeholder: '搜索' + WORD,
              'aria-label': '搜索' + WORD,
              onChange: function (e) { setQ(e.target.value) },
            })
          ),
          h('button', {
            type: 'button',
            className: 'dsh-apps-new',
            onClick: function () { setShowNew(true) },
          }, '+ 创建')
        ),

        /* 横幅。这里不报数量：应用可以自己加，写死数字等于给能力划上限 */
        h('div', { className: 'dsh-apps-hero' },
          h('h2', null, '把业务场景装成' + WORD + '，一键开工'),
          h('p', null, '每个' + WORD + '自带独立人设、工具与入口问题。点开即用，互不干扰。'),
          h('div', { className: 'art', 'aria-hidden': 'true' },
            apps.slice(0, 3).map(function (a, i) {
              return h(Avatar, { key: i, app: a })
            })
          )
        ),

        /* 分区 + 分类 */
        h('div', { className: 'dsh-apps-secrow' },
          h('div', { className: 'dsh-apps-sec' }, q.trim() ? '搜索结果' : '全部' + WORD),
          h('div', { className: 'dsh-apps-chips' },
            ['全部'].concat(cats).map(function (c) {
              return h('button', {
                key: c,
                type: 'button',
                className: 'dsh-apps-chip' + (cat === c ? ' on' : ''),
                onClick: function () { setCat(c) },
              }, c)
            })
          )
        ),

        shown.length
          ? h('div', { className: 'dsh-apps-grid' },
              shown.map(function (a) {
                return h(AppCard, {
                  key: a.id,
                  app: a,
                  onOpen: onOpen,
                  onTip: tip.show,
                  onTipEnd: tip.hide,
                })
              })
            )
          : h('div', { className: 'dsh-apps-empty' }, '没有匹配的' + WORD + '。换个关键词或清掉分类筛选。'),

        tip.node,
        showNew ? h(NewAppDialog, { ctx: ctx, onClose: function () { setShowNew(false) } }) : null
      )
    }

    /* ------------------------------------------------ 会话页标签栏 */

    /**
     * 输入框上方的应用标签栏。
     *
     * 归属判断直接读会话投影里的 agentPreset：本插件的预设 id 一律是 app-<id>，
     * 所以会话属于哪个应用由宿主自己记着，不需要插件另存映射。
     * 非应用会话读不到 app- 前缀，整栏不渲染。
     */
    /**
     * 把一条入口的 prompt 写进输入框草稿。
     *
     * 两个 API 都试：setDraft 是直接覆盖，requestDraftInitialization 用在
     * 草稿还没初始化出来的时机。宿主版本不同暴露的方法不同，所以两条路都留着。
     */
    function fillDraft(inputActions, prompt) {
      try {
        if (inputActions && typeof inputActions.setDraft === 'function') {
          inputActions.setDraft(prompt)
          return true
        }
        if (inputActions && typeof inputActions.requestDraftInitialization === 'function') {
          inputActions.requestDraftInitialization({ prompt: prompt, whenDraftExists: 'replace' })
          return true
        }
      } catch (e) {
        window.console.warn('[dsh-apps] 写入草稿失败：', e)
      }
      return false
    }

    /**
     * 会话输入框上方的应用入口条。
     *
     * 单行两态：
     *   默认态 —— 一排业务场景胶囊（5 类）
     *   展开态 —— 点中某个场景后，整行换成该场景的提问，左侧留一个返回
     * 两态共用一行高度，不叠加、不换行，换场景就是换内容。
     *
     * 归属判断直接读会话投影里的 agentPreset：本插件的预设 id 一律是 app-<id>，
     * 所以会话属于哪个应用由宿主自己记着，不需要插件另存映射。
     */
    function AppsDock(props) {
      const ctx = props.ctx
      const useSessions = props.useSessions
      const inputActions = props.inputActions
      const sessionId = props.sessionId
      const apps = readCatalog(ctx)
      const tip = useTip()

      const appId = useSessionApp(useSessions, sessionId)

      const app = appId
        ? apps.find(function (a) { return a.id === appId })
        : null

      /* 展开态：当前打开的场景（mode）。null 表示停在场景列表 */
      const openState = react.useState(null)
      const openId = openState[0]
      const setOpenId = openState[1]

      /* 最近点中的那条提问，给它一个选中态 */
      const lastState = react.useState(null)
      const lastLabel = lastState[0]
      const setLastLabel = lastState[1]

      /* 横滚到最右时把右端渐隐关掉，否则最后一颗看起来像被切了一半 */
      const wrapRef = react.useRef(null)
      const scrollRef = react.useRef(null)
      const onScroll = react.useCallback(function () {
        const box = scrollRef.current
        const wrap = wrapRef.current
        if (!box || !wrap) return
        const atEnd = box.scrollLeft + box.clientWidth >= box.scrollWidth - 2
        wrap.classList.toggle('dsh-apps-scrollend', atEnd)
      }, [])

      const modes = app ? app.modes || [] : []
      const starters = app ? app.starters || [] : []

      /* 没配 modes 的应用把 starters 按 group 当场景用，交互保持一致 */
      const scenes = react.useMemo(function () {
        if (modes.length) return modes
        const out = []
        const seen = new Set()
        for (const s of starters) {
          const g = s.group || '快捷提问'
          if (seen.has(g)) continue
          seen.add(g)
          out.push({
            id: g,
            title: g,
            scenes: [{
              id: g,
              title: g,
              questions: starters.filter(function (x) { return (x.group || '快捷提问') === g }),
            }],
          })
        }
        return out
      }, [modes, starters])

      const open = scenes.find(function (m) { return m.id === openId }) || null

      /* 展开态这一行显示的内容：该场景下所有提问，带上所属 scene */
      const questions = react.useMemo(function () {
        if (!open) return []
        return open.scenes.reduce(function (acc, s) {
          return acc.concat(s.questions.map(function (q) {
            return {
              scene: s.id,
              label: q.label,
              prompt: q.prompt,
            }
          }))
        }, [])
      }, [open])

      const rowCount = open ? questions.length : scenes.length

      /* 内容不够宽时也要先算一次，避免明明没有溢出却挂着渐隐 */
      react.useEffect(function () {
        onScroll()
        const box = scrollRef.current
        if (!box) return
        const ro = new ResizeObserver(onScroll)
        ro.observe(box)
        return function () { ro.disconnect() }
      }, [app ? app.id : null, openId, rowCount])

      if (!app) return null

      /* 点场景：整行换成它的提问 */
      function enter(m) {
        setOpenId(m.id)
        setLastLabel(null)
      }

      /* 返回：回到场景列表 */
      function back() {
        setOpenId(null)
        setLastLabel(null)
      }

      /* 点提问：写入草稿。这条会填进输入框，可以再换一条 */
      function pick(q) {
        fillDraft(inputActions, q.prompt)
        setLastLabel(q.label)
      }

      const isOpen = !!open

      return h(
        'div',
        {
          className: 'dsh-apps-dock' + (isOpen ? ' dsh-apps-dock-open' : ''),
          'data-apps-dock': app.id,
          'data-dock-state': isOpen ? 'questions' : 'scenes',
        },

        h('div', { className: 'dsh-apps-dockrow' },

          /* 只有展开态左侧才有东西：返回键。默认态直接是场景胶囊，
             应用是谁从会话标题就能看出来，不必在输入框上方再报一次 */
          isOpen
            ? h('button', {
                type: 'button',
                className: 'dsh-apps-back',
                'data-dock-back': '1',
                title: '返回场景',
                onClick: back,
              },
                h('span', { className: 'ar', 'aria-hidden': 'true' }, '←'),
                h('span', { className: 'tx' }, open.title)
              )
            : null,

          h('div', { className: 'dsh-apps-dockwrap', ref: wrapRef },
            h('div', {
              className: 'dsh-apps-docklist',
              ref: scrollRef,
              onScroll: onScroll,
            },

              /* 默认态：场景胶囊 */
              isOpen
                ? questions.map(function (q, i) {
                    const on = lastLabel === q.label
                    return h('button', {
                      key: i,
                      type: 'button',
                      className: 'dsh-apps-dockpill' + (on ? ' on' : ''),
                      'data-dock-question': i,
                      'aria-pressed': on ? 'true' : 'false',
                      onClick: function () { pick(q) },
                      onMouseMove: function (e) {
                        tip.show(e, q.label, String(q.prompt || '').slice(0, 90) + '…')
                      },
                      onMouseLeave: function () { tip.hide() },
                    },
                      h(Icon, { name: 'sparkle', size: 14, className: 'gl' }),
                      h('span', { className: 'tx' }, q.label)
                    )
                  })
                : scenes.map(function (m, i) {
                    return h('button', {
                      key: m.id,
                      type: 'button',
                      className: 'dsh-apps-dockpill',
                      'data-dock-scene': m.id,
                      onClick: function () { enter(m) },
                    },
                      h(Icon, { name: m.icon || 'sparkle', size: 14, className: 'gl' }),
                      h('span', { className: 'tx' }, m.title)
                    )
                  })
            )
          )
        ),

        tip.node
      )
    }

    /* ------------------------------------------------------ 详情页 */

    function AppDetail(props) {
      const app = props.app
      const onBack = props.onBack
      const onStart = props.onStart

      const modes = app.modes || []

      /* 有 modes 的应用用标签页分场景，没有的把 starters 按 group 分组 */
      const tabs = modes.length
        ? modes
        : (function () {
            const out = []
            const seen = new Set()
            for (const s of app.starters || []) {
              const g = s.group || '快捷提问'
              if (seen.has(g)) continue
              seen.add(g)
              out.push({
                id: g,
                title: g,
                scenes: [{ id: g, title: g, questions: (app.starters || []).filter(function (x) { return (x.group || '快捷提问') === g }) }],
              })
            }
            return out
          })()

      const tabState = react.useState(null)
      const tabId = tabState[0]
      const setTabId = tabState[1]

      const active = tabs.find(function (t) { return t.id === tabId }) ||
        tabs.find(function (t) { return t.default }) ||
        tabs[0] || null

      const totalQ = tabs.reduce(function (n, t) {
        return n + t.scenes.reduce(function (m, s) { return m + s.questions.length }, 0)
      }, 0)

      return h(
        'div',
        { className: 'dsh-apps-inner' },
        h('button', { type: 'button', className: 'dsh-apps-bk', onClick: onBack }, '← 全部' + WORD),

        h('div', { className: 'dsh-apps-dhead' },
          h(Avatar, { app: app }),
          h('div', null,
            h('h1', null, app.name),
            h('span', { className: 'dsh-apps-tg' }, app.tag),
            totalQ
              ? h('span', { className: 'dsh-apps-dmeta' },
                  tabs.length + ' 类场景 · ' +
                  tabs.reduce(function (n, t) { return n + t.scenes.length }, 0) + ' 个场景 · ' +
                  totalQ + ' 条提问')
              : null
          )
        ),
        h('p', { className: 'dsh-apps-dsum' }, app.summary),

        /* 业务场景切换 */
        tabs.length > 1
          ? h('div', { className: 'dsh-apps-tabs' },
              tabs.map(function (t) {
                return h('button', {
                  key: t.id,
                  type: 'button',
                  className: 'dsh-apps-tab' + (active && active.id === t.id ? ' on' : ''),
                  'data-detail-tab': t.id,
                  onClick: function () { setTabId(t.id) },
                },
                  h(Icon, { name: t.icon || 'sparkle', size: 15, className: 'gl' }),
                  h('span', null, t.title)
                )
              })
            )
          : null,

        active
          ? h('div', null,
              active.scenes.map(function (sc) {
                return h('div', { key: sc.id, className: 'dsh-apps-scene', 'data-detail-scene': sc.id },
                  h('div', { className: 'dsh-apps-g' },
                    null,
                    h('span', null, sc.title)
                  ),
                  h('div', { className: 'dsh-apps-st' },
                    sc.questions.map(function (s, si) {
                      return h(
                        'button',
                        {
                          key: si,
                          type: 'button',
                          className: 'dsh-apps-s',
                          'data-starter': app.id + ':' + sc.id + ':' + si,
                          onClick: function () { onStart(app, s) },
                        },
                        h(Icon, { name: 'sparkle', size: 12, className: 'gl' }),
                        h('span', null, s.label),
                        h('span', { className: 'ar', 'aria-hidden': 'true' }, '↗')
                      )
                    })
                  )
                )
              })
            )
          : h('div', { className: 'dsh-apps-empty' }, '这个' + WORD + '还没有配置引导提问。'),

        /* 工作台的配置组成。引导提问在上面已经按场景铺开了，
           这里补另外三样：技能、连接器、提示词。 */
        ((app.skills || []).length > 0 || (app.connectors || []).length > 0 || !!app.prompt)
          ? h('div', { className: 'dsh-apps-pn' },
              h('b', null, '配置'),
              h('div', { className: 'dsh-apps-cfg' },

                (app.skills || []).length
                  ? h('div', { className: 'dsh-apps-cfgrow', 'data-cfg': 'skills' },
                      h('span', { className: 'k' }, '技能'),
                      h('span', { className: 'v' },
                        app.skills.map(function (s, i) {
                          return h('span', { key: i, className: 'dsh-apps-cfgtag' }, s)
                        })
                      )
                    )
                  : null,

                (app.connectors || []).length
                  ? h('div', { className: 'dsh-apps-cfgrow', 'data-cfg': 'connectors' },
                      h('span', { className: 'k' }, '连接器'),
                      h('span', { className: 'v' },
                        app.connectors.map(function (s, i) {
                          return h('span', { key: i, className: 'dsh-apps-cfgtag' }, s)
                        })
                      )
                    )
                  : null,

                app.prompt
                  ? h('div', { className: 'dsh-apps-cfgrow', 'data-cfg': 'prompt' },
                      h('span', { className: 'k' }, '提示词'),
                      h('span', { className: 'v' },
                        h('span', { className: 'dsh-apps-cfgtext' }, app.prompt)
                      )
                    )
                  : null
              )
            )
          : null,

        (app.capabilities || []).length
          ? h('div', { className: 'dsh-apps-pn' },
              h('b', null, '能做什么'),
              h('ul', { className: 'dsh-apps-ul' },
                app.capabilities.map(function (c, i) { return h('li', { key: i }, c) })
              )
            )
          : null,

        (app.limits || []).length
          ? h('div', { className: 'dsh-apps-pn' },
              h('b', null, '边界说明'),
              h('ul', { className: 'dsh-apps-ul' },
                app.limits.map(function (c, i) { return h('li', { key: i }, c) })
              )
            )
          : null
      )
    }

    /* ------------------------------------------------------ 面板根 */

    function AppsPage(props) {
      const ctx = props.ctx
      const apps = readCatalog(ctx)
      const st = react.useState(null)
      const activeId = st[0]
      const setActiveId = st[1]

      const active = apps.find(function (a) { return a.id === activeId }) || null

      function open(app) { setActiveId(app.id) }
      function back() { setActiveId(null) }

      function start(app, starter) {
        const workspace = ctx.get('uiWorkspace')
        if (!workspace || typeof workspace.startSession !== 'function') {
          window.console.warn('[dsh-apps] uiWorkspace 不可用，无法新建会话')
          return
        }
        workspace.startSession(undefined, {
          prompt: starter.prompt,
          agentPreset: app.preset,
          whenDraftExists: 'replace',
        })
      }

      return h(
        'div',
        { className: 'dsh-apps-root' },
        active
          ? h(AppDetail, { app: active, onBack: back, onStart: start })
          : h(AppList, { apps: apps, onOpen: open, ctx: ctx })
      )
    }

    /* ------------------------------------------------------ 侧栏图标 */

    function AppsIcon(props) {
      const active = props && props.active
      return h(
        'span',
        {
          style: {
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '100%',
            height: '100%',
            lineHeight: 1,
            opacity: active ? 1 : 0.72,
          },
          'aria-hidden': 'true',
        },
        h('svg', {
          width: 17,
          height: 17,
          viewBox: '0 0 16 16',
          fill: 'none',
          stroke: 'currentColor',
          strokeWidth: 1.5,
          strokeLinecap: 'round',
          strokeLinejoin: 'round',
        },
          h('rect', { x: 1.6, y: 1.6, width: 5.1, height: 5.1, rx: 1.3 }),
          h('rect', { x: 9.3, y: 1.6, width: 5.1, height: 5.1, rx: 1.3 }),
          h('rect', { x: 1.6, y: 9.3, width: 5.1, height: 5.1, rx: 1.3 }),
          h('rect', { x: 9.3, y: 9.3, width: 5.1, height: 5.1, rx: 1.3 })
        )
      )
    }

    /* --------------------------------------------------------- 入口 */

    function apply(ctx) {
      /* 样式随插件卸载一起移除 */
      ctx.effect(function () {
        const style = document.createElement('style')
        style.setAttribute('data-plugin-css', 'dsh-apps')
        style.textContent = CSS
        document.head.appendChild(style)
        return function () { style.remove() }
      }, 'dsh-apps: styles')

      /* 侧边栏入口 + 主面板 */
      ctx.slots.inject('sidebar.panellist', function () {
        try {
          return ctx.slots.register(
            { name: 'sidebar.panellist', id: PANEL_ID, order: PARENT_ORDER, label: WORD },
            AppsIcon
          )
        } catch (e) {
          window.console.warn('[dsh-apps] 侧栏入口注册失败：', e)
          return function () {}
        }
      })

      ctx.slots.inject('main', function () {
        try {
          return ctx.slots.register(
            { name: 'main', key: PANEL_ID },
            function AppsPanel() { return h(AppsPage, { ctx: ctx }) }
          )
        } catch (e) {
          window.console.warn('[dsh-apps] 主面板注册失败：', e)
          return function () {}
        }
      })

      /* 会话输入框上方的应用标签栏：只在该会话属于某个应用时出现 */
      ctx.slots.inject('conversation.input.dock', function () {
        try {
          return ctx.slots.register(
            { name: 'conversation.input.dock', id: 'dsh-apps', order: 20 },
            function AppsDockEntry(props) {
              return h(AppsDock, Object.assign({ ctx: ctx }, props))
            }
          )
        } catch (e) {
          window.console.warn('[dsh-apps] 会话标签栏注册失败：', e)
          return function () {}
        }
      })

      /* 输入框下方：相关提问与常见问题。
         宿主没有提供这个位置的槽位（input.dock 在上方，composer.dock 是底栏细条），
         所以由 AppsDock 里的 hook 直接把 DOM 插到输入框卡片后面，这里不再注册。 */
    }

    return {
      name: 'dsh-apps',
      inject: inject,
      apply: apply,
    }
  },
})
