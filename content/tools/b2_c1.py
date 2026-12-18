from lib import unit, choose, fill, rewrite, topic

# ---------------- B2 ----------------
unit("B2-T-01","B2","tense",1,"Past Perfect in incident reports",
 "Make the order of past events clear.",
 "had + V3 cho việc xảy ra trước một việc khác trong quá khứ. Rất hữu ích khi viết báo cáo sự cố: By the time we noticed, the job had failed three times.",
 ["had + past participle (earlier past)","by the time / before / when + past simple"],
 ["By the time we were paged, the queue had grown to 50,000 messages.","The deploy failed because someone had changed the config."],
 [("When we checked, the job already failed.","When we checked, the job had already failed.","Việc xảy ra trước → had + V3."),("We had deploy it before.","We had deployed it before.","Cần V3.")],
 "Write two sentences of an incident timeline using had + V3.",
 [choose("By the time QA started, we ___ the fix.",["had deployed","have deployed","deploy"],"had deployed","Việc xong trước một mốc quá khứ → Past Perfect."),
  rewrite("Make the order clear.","The alert fired. Before that the disk filled up.","The alert fired because the disk had filled up.","Dùng had + V3 cho việc xảy ra trước.",["The disk had filled up before the alert fired."])])

unit("B2-T-02","B2","tense",2,"Future Continuous and Future Perfect",
 "Talk about work in progress and done-by points in the future.",
 "will be + V-ing: việc đang diễn ra tại một thời điểm tương lai. will have + V3: việc sẽ xong trước một mốc tương lai.",
 ["will be + verb-ing (in progress then)","will have + past participle (done by then)"],
 ["I'll be running the migration tonight, so expect some slowness.","By Friday we'll have finished the API changes."],
 [("By Friday we will finish.","By Friday we'll have finished.","Xong trước mốc tương lai → will have + V3."),("Tomorrow at 10 I will test.","Tomorrow at 10 I'll be testing.","Đang diễn ra tại thời điểm đó → will be + V-ing.")],
 "Tell a client what will be done by a date.",
 [choose("By the end of the sprint, we ___ the new dashboard.",["will have shipped","will ship now","ship"],"will have shipped","Xong trước mốc → Future Perfect."),
  fill("Don't call at 3 — I ___ (present) the demo.","will be presenting","Đang diễn ra lúc 3 giờ → will be + V-ing.",["'ll be presenting","am presenting"])])

unit("B2-T-03","B2","tense",3,"Passive in all tenses, and reporting",
 "Write neutral, professional updates.",
 "Bị động ở các thì: is being + V3, has been + V3, will be + V3. Dùng để viết trung lập, không đổ lỗi: The issue has been resolved.",
 ["is being / has been / will be + past participle","It has been decided that …"],
 ["The issue has been resolved.","Your request is being reviewed.","The old endpoint will be removed in March."],
 [("The issue has resolved.","The issue has been resolved.","Bị động cần been."),("The data is backup every night.","The data is backed up every night.","Cần V3.")],
 "Rewrite a status update in a neutral, passive style.",
 [choose("Your access ___ by the end of today.",["will be restored","will restore","is restore"],"will be restored","Bị động tương lai."),
  rewrite("Make it neutral for a client.","We are fixing your issue now.","Your issue is currently being worked on.","Bị động tiếp diễn: is being + V3.",["Your issue is being fixed.","Your issue is currently being fixed."],"client")])

unit("B2-T-04","B2","tense",4,"Reported speech",
 "Report what someone said in a meeting.",
 "Lùi thì khi tường thuật: is → was, will → would, can → could. Có thể không lùi thì nếu điều được nói vẫn còn đúng. Với said/told, chú ý told + người.",
 ["said (that) + clause (backshift)","told + person + (that) …","asked + if / wh- + clause"],
 ["The client said they would need it by June.","Sarah asked if we could add SSO.","David told me the budget was approved."],
 [("She said me that…","She told me that…","said không đi trực tiếp với người."),("He asked can we finish?","He asked if we could finish.","Câu hỏi tường thuật dùng if + trật tự câu kể.")],
 "Summarise what the client asked for in the last call.",
 [rewrite("Report it.","Sarah: \"Can you add SSO?\"","Sarah asked if we could add SSO.","asked if + lùi thì can → could.",["Sarah asked whether we could add SSO.","Sarah asked if we can add SSO."]),
  fill("The PM said the release ___ (be) delayed.","would be","will → would khi tường thuật (không lùi nếu vẫn còn đúng).",["will be","was going to be"])])

unit("B2-T-05","B2","tense",5,"Third conditional",
 "Talk about what could have happened differently.",
 "Loại 3: If + had + V3, would have + V3 (giả định về quá khứ, không thể thay đổi). Hữu ích trong retro, nhìn lại mà không đổ lỗi.",
 ["If + had + past participle, … would have + past participle"],
 ["If we had added an alert, we would have caught it earlier.","If we had tested on Safari, we wouldn't have missed the bug."],
 [("If we added an alert, we would catch it earlier.","If we had added an alert, we would have caught it earlier.","Giả định quá khứ → loại 3.")],
 "Write one lesson learned for a retro using a third conditional.",
 [choose("If we ___ the load test, we would have seen the bottleneck.",["had run","ran","have run"],"had run","Loại 3: If + had + V3.")])

unit("B2-T-06","B2","tense",6,"Past modals: must have, might have, should have",
 "Guess about the past and talk about mistakes calmly.",
 "must have + V3: chắc hẳn đã. might/could have + V3: có thể đã. should have + V3: lẽ ra nên (nhận lỗi/nhìn lại).",
 ["must / might / could have + past participle","should / shouldn't have + past participle"],
 ["The cache must have expired.","We should have tested it on Safari.","The email might have gone to spam."],
 [("The cache must expired.","The cache must have expired.","Suy đoán quá khứ: must have + V3."),("We should tested it.","We should have tested it.","should have + V3.")],
 "Explain a likely cause of yesterday's issue.",
 [fill("The job ___ (must / fail) during the night — there's no output.","must have failed","Suy đoán chắc chắn về quá khứ.")])

unit("B2-PT-01","B2","pattern",1,"If we …, we'll … (trade-offs)",
 "Explain a trade-off to a manager or client.",
 "Trình bày lựa chọn và hệ quả: If we add this now, we'll need one more week. Rõ ràng, trung lập.",
 ["If we + present, we'll + verb; if not, …"],
 ["If we add SSO now, we'll need one more sprint.","If we skip the refactor, we'll move faster now but slower later."],
 [("If we will add it, it delays.","If we add it, it'll delay the release.","Không dùng will trong mệnh đề If.")],
 "Explain one trade-off in a scope discussion.",
 [rewrite("Make it a clear trade-off.","Add feature = late one week.","If we add this feature, we'll need one more week.","If + present, will + verb.",["If we add this feature, we will need one more week.","If we add this feature, we'll need an extra week."],"client")],
 audience=["manager","client"])

unit("B2-PT-02","B2","pattern",2,"It might be worth + V-ing",
 "Suggest something softly.",
 "Gợi ý nhẹ nhàng, không áp đặt: It might be worth checking the logs first.",
 ["It might be worth + verb-ing"],
 ["It might be worth adding a retry here.","It might be worth asking the client first."],
 [("It might be worth to check.","It might be worth checking.","worth + V-ing.")],
 "Suggest an improvement in a code review.",
 [fill("It might be worth ___ (add) a unit test for this.","adding","worth + V-ing.")])

unit("B2-PT-03","B2","pattern",3,"Would it be possible to + verb…?",
 "Make a careful request to a client.",
 "Nhờ một cách rất lịch sự, đặc biệt khi yêu cầu có thể gây phiền: Would it be possible to move the call to Thursday?",
 ["Would it be possible to + verb …?"],
 ["Would it be possible to extend the deadline by two days?","Would it be possible to get test accounts?"],
 [("Is it possible you extend?","Would it be possible to extend the deadline?","Cấu trúc chuẩn: Would it be possible to + V.")],
 "Ask a client to change a date.",
 [rewrite("Make it very polite.","Change the meeting to Thursday.","Would it be possible to move the meeting to Thursday?","Would it be possible to + V.",[],"client")],
 audience=["client"])

unit("B2-PT-04","B2","pattern",4,"I'd suggest + V-ing / that we …",
 "Recommend a direction in a discussion.",
 "Đưa đề xuất rõ ràng nhưng vẫn mở: I'd suggest splitting the ticket. / I'd suggest that we wait for QA.",
 ["I'd suggest + verb-ing","I'd suggest (that) we + verb"],
 ["I'd suggest splitting this ticket into two.","I'd suggest that we wait for QA before releasing."],
 [("I suggest to split.","I'd suggest splitting.","suggest + V-ing, không dùng to.")],
 "Recommend one change to a plan.",
 [fill("I'd suggest ___ (move) the demo to next week.","moving","suggest + V-ing.")])

unit("B2-PT-05","B2","pattern",5,"Unfortunately, we won't be able to … because …",
 "Say no to a request professionally.",
 "Từ chối kèm lý do và phương án thay thế: Unfortunately, we won't be able to include this in the current sprint, but we can …",
 ["Unfortunately, we won't be able to + verb + because …, but we can …"],
 ["Unfortunately, we won't be able to include this in the current sprint, but we can plan it for the next one."],
 [("We can't do it.","Unfortunately, we won't be able to do this now, but we can plan it for next sprint.","Từ chối cộc; cần lịch sự + phương án.")],
 "Decline a scope change and offer an alternative.",
 [rewrite("Make it client-safe.","Can't do it this sprint.","Unfortunately, we won't be able to fit this into the current sprint, but we can plan it for the next one.","Từ chối lịch sự + phương án thay thế.",["Unfortunately, we won't be able to include this in the current sprint, but we can plan it for the next one."],"client")],
 audience=["client","manager"])

unit("B2-PT-06","B2","pattern",6,"The main reason is that …",
 "Explain the cause clearly.",
 "Nêu lý do chính trước, chi tiết sau. Giúp người đọc nắm ý ngay.",
 ["The main reason is that + clause","This is mainly because + clause"],
 ["The main reason is that the third-party API is slow.","This is mainly because the data set doubled."],
 [("The main reason is because…","The main reason is that…","Tránh lặp reason… because.")],
 "Explain why a task took longer than estimated.",
 [fill("The main reason is ___ the requirements changed.","that","The main reason is that…")])

topic("B2","T1","Estimates and risk",[
 ("trade-off","noun","sự đánh đổi","There's a trade-off between speed and quality.",["make a trade-off"],"neutral"),
 ("dependency","noun","sự phụ thuộc","We have a dependency on the payments team.",["external dependency"],"neutral"),
 ("risk","noun","rủi ro","The main risk is the data migration.",["high risk","flag a risk"],"neutral"),
 ("buffer","noun","thời gian dự phòng","I added a two-day buffer.",["add a buffer"],"neutral"),
 ("assumption","noun","giả định","This estimate is based on two assumptions.",["make an assumption"],"neutral"),
 ("mitigate","verb","giảm thiểu","We can mitigate this with a feature flag.",["mitigate a risk"],"formal"),
 ("slip","verb","bị trễ (lịch)","The release might slip by a week.",["the date slips"],"neutral"),
 ("commit to","verb","cam kết","We can't commit to that date yet.",["commit to a date"],"neutral")])
topic("B2","T2","Architecture talk",[
 ("scalable","adjective","mở rộng được","The current design isn't scalable.",["highly scalable"],"neutral"),
 ("bottleneck","noun","nút thắt","The database is the bottleneck.",["performance bottleneck"],"neutral"),
 ("latency","noun","độ trễ","Latency went up after the release.",["high latency","p95 latency"],"neutral"),
 ("throughput","noun","thông lượng","We need higher throughput.",["increase throughput"],"neutral"),
 ("coupling","noun","sự phụ thuộc chặt giữa các phần","There's too much coupling between services.",["tight coupling","loose coupling"],"neutral"),
 ("migrate","verb","chuyển đổi, di chuyển","We'll migrate to Postgres 16.",["migrate data","migrate to"],"neutral"),
 ("deprecate","verb","ngừng hỗ trợ dần","We'll deprecate the v1 API in March.",["deprecate an endpoint"],"formal"),
 ("legacy","adjective","(hệ thống/code) cũ, có từ trước và vẫn đang chạy","It's legacy code with no tests.",["legacy system","legacy code"],"neutral")])

# ---------------- C1 ----------------
unit("C1-T-01","C1","tense",1,"Narrative tenses for postmortems",
 "Write a clear, blameless incident story.",
 "Kết hợp Past Simple (sự kiện chính), Past Continuous (bối cảnh), Past Perfect (việc xảy ra trước) và bị động (không đổ lỗi) để kể sự cố mạch lạc.",
 ["Past simple (main events)","Past continuous (background)","Past perfect (earlier)","Passive (neutral)"],
 ["At 02:10, while the nightly job was running, the database reached its connection limit. A config change that had been deployed earlier that day had lowered the limit."],
 [("At 2am the database reach limit because config was change.","At 02:10 the database reached its limit because the config had been changed earlier.","Cần Past Simple cho sự kiện chính và had been + V3 cho nguyên nhân trước đó.")],
 "Write the first three lines of a postmortem timeline.",
 [rewrite("Rewrite as a blameless postmortem line.","Minh changed config, then database died at 2am.","At 02:10 the database ran out of connections; a config change earlier that day had lowered the limit.","Dùng Past Simple + Past Perfect, không nêu tên người.")])

unit("C1-T-02","C1","tense",2,"Mixed conditionals",
 "Link past decisions and present results precisely.",
 "If + had + V3, would + V (quá khứ → hiện tại). If + Past, would have + V3 (hiện tại → quá khứ). Dùng khi phân tích quyết định.",
 ["If + had + past participle, would + verb (now)","If + past simple, would have + past participle"],
 ["If we had chosen a managed queue, we wouldn't be on call for this now.","If our tests were faster, we would have caught it before release."],
 [("If we chose a managed queue, we wouldn't be on call now.","If we had chosen a managed queue, we wouldn't be on call now.","Quyết định trong quá khứ → had + V3.")],
 "Explain how one past decision affects today.",
 [choose("If we ___ the API earlier, we wouldn't be blocked now.",["had versioned","versioned","have versioned"],"had versioned","Quá khứ → hiện tại: If + had + V3, would + V.")])

unit("B2-T-07","B2","tense",7,"Tense distancing for politeness",
 "Use past forms to sound softer and more diplomatic.",
 "Dùng thì quá khứ/tiếp diễn để làm mềm yêu cầu: I was wondering if…, We were hoping to…, I wanted to check… Không mang nghĩa quá khứ.",
 ["I was wondering if + past / could …","We were hoping to + verb","I wanted to check + if / whether …"],
 ["I was wondering if we could revisit the timeline.","We were hoping to get your feedback by Friday."],
 [("I wonder you can revisit.","I was wondering if you could revisit it.","Dạng lịch sự: I was wondering if + could.")],
 "Ask a senior stakeholder for something sensitive.",
 [rewrite("Make it diplomatic.","We want feedback Friday.","We were hoping to get your feedback by Friday.","Tense distancing làm câu mềm hơn.",["We were hoping to receive your feedback by Friday."],"client")])

unit("C1-T-03","C1","tense",3,"Inversion for formal writing",
 "Add emphasis in formal emails and reports.",
 "Đảo ngữ sau trạng từ phủ định/giới hạn: Not only…, Only after…, At no point… Dùng ít, cho văn bản trang trọng.",
 ["Not only + auxiliary + subject …, but …","Only after + clause + auxiliary + subject …","At no point + auxiliary + subject …"],
 ["Not only did the fix reduce latency, but it also cut costs by 20%.","At no point was customer data exposed."],
 [("Not only the fix reduced latency…","Not only did the fix reduce latency…","Đảo trợ động từ did lên trước chủ ngữ.")],
 "Write one strong sentence for a quarterly report.",
 [rewrite("Use inversion.","Customer data was never exposed at any point.","At no point was customer data exposed.","At no point + was + subject.",["At no time was customer data exposed."])])

unit("C1-PT-01","C1","pattern",1,"It seems / appears that …",
 "Hedge a conclusion in writing.",
 "Rào đón khi kết luận chưa chắc 100%: It appears that the spike was caused by a retry loop.",
 ["It seems / appears that + clause","This suggests that + clause"],
 ["It appears that the spike was caused by a retry loop.","This suggests that the cache is too small."],
 [("It seems the spike is because retry.","It seems that the spike was caused by retries.","Cấu trúc đầy đủ, dùng bị động cho nguyên nhân.")],
 "Write a careful conclusion for an investigation.",
 [fill("It ___ that the issue only affects Android 12.","appears","It appears that … (rào đón trang trọng).",["seems"])])

unit("C1-PT-02","C1","pattern",2,"What we need is … (cleft)",
 "Focus attention on the key point.",
 "Câu chẻ để nhấn mạnh: What we need is a clear owner. / The thing that worries me is …",
 ["What + subject + verb + is + noun / clause","The thing that … is …"],
 ["What we need is a clear owner for this service.","The thing that worries me is the lack of tests."],
 [("What we need it is…","What we need is…","Không lặp it.")],
 "Make your main point stand out in a meeting summary.",
 [rewrite("Add emphasis.","We need a clear owner.","What we need is a clear owner.","Câu chẻ What + S + V + is …")])

unit("C1-PT-03","C1","pattern",3,"I take your point, but …",
 "Disagree respectfully.",
 "Ghi nhận ý người khác rồi đưa quan điểm: I take your point, but I'm concerned about … / I see where you're coming from; however, …",
 ["I take your point, but + concern","I see where you're coming from; however, …"],
 ["I take your point, but I'm concerned about the migration risk.","I see where you're coming from; however, the data suggests otherwise."],
 [("You are wrong.","I take your point, but I see it a bit differently.","Phản biện tôn trọng, không đối đầu.")],
 "Disagree with a lead's proposal in one sentence.",
 [rewrite("Make it respectful.","No, this plan is bad for performance.","I take your point, but I'm concerned about the performance impact.","Ghi nhận trước, nêu lo ngại sau.",[],"manager")],
 audience=["manager","client"])

unit("C1-PT-04","C1","pattern",4,"Had we known …, we would have …",
 "Write formal lessons learned.",
 "Đảo ngữ điều kiện loại 3, trang trọng: Had we known about the limit, we would have planned differently.",
 ["Had + subject + past participle, … would have + past participle"],
 ["Had we known about the rate limit, we would have batched the requests."],
 [("If we had know…","Had we known…","Đảo had lên đầu, bỏ if; cần V3 known.")],
 "Write one formal lesson-learned sentence.",
 [rewrite("Use the formal form.","If we had known the limit, we would have batched requests.","Had we known about the limit, we would have batched the requests.","Đảo ngữ: Had + S + V3.",["Had we known the limit, we would have batched the requests."])])

unit("B2-PT-07","B2","pattern",7,"Just to clarify / To recap …",
 "Lead a meeting to a clear outcome.",
 "Chốt lại và làm rõ trong họp: To recap, we've agreed to … / Just to clarify, the owner is …",
 ["To recap, we've agreed to + verb …","Just to clarify, + clause"],
 ["To recap, we've agreed to ship the MVP on the 15th and review scope next week.","Just to clarify, Linh owns the migration."],
 [("Recap: ship 15th.","To recap, we've agreed to ship on the 15th.","Câu đầy đủ, rõ người và việc.")],
 "Close a meeting with a two-line recap.",
 [fill("To ___, we've agreed to freeze the scope on Friday.","recap","To recap, …")])

topic("C1","T1","Strategy and stakeholders",[
 ("alignment","noun","sự thống nhất","We need alignment with the product team.",["get alignment","alignment on"],"formal"),
 ("buy-in","noun","sự ủng hộ, đồng thuận","We need buy-in from leadership.",["get buy-in"],"neutral"),
 ("rationale","noun","lý do, cơ sở của quyết định","Please add the rationale to the design doc.",["the rationale behind"],"formal"),
 ("caveat","noun","lưu ý, điều kiện đi kèm","One caveat: this only works for new users.",["with one caveat"],"formal"),
 ("ownership","noun","tinh thần/trách nhiệm làm chủ (một service, đầu việc)","The team takes ownership of the service.",["take ownership"],"neutral"),
 ("escalate","verb","báo lên cấp trên","Let's escalate this to the account manager.",["escalate an issue"],"formal"),
 ("consensus","noun","sự đồng thuận","We reached consensus on the design.",["reach consensus"],"formal"),
 ("stakeholder","noun","bên liên quan","Let's update the stakeholders weekly.",["key stakeholder"],"formal")])
topic("C1","T2","Incidents and postmortems",[
 ("degradation","noun","sự suy giảm (hiệu năng, dịch vụ)","Users saw a partial degradation for 20 minutes.",["service degradation","performance degradation"],"formal"),
 ("mitigation","noun","biện pháp giảm thiểu","Mitigation: we disabled the feature flag.",["temporary mitigation"],"formal"),
 ("remediation","noun","biện pháp khắc phục triệt để","Remediation will take two sprints.",["remediation plan"],"formal"),
 ("contributing factor","noun","yếu tố góp phần","A missing alert was a contributing factor.",["main contributing factor"],"formal"),
 ("blameless","adjective","không đổ lỗi","We run blameless postmortems.",["blameless postmortem"],"neutral"),
 ("safeguard","noun","biện pháp bảo vệ, chốt chặn","We added a safeguard against double charges.",["put safeguards in place"],"formal"),
 ("SLA","noun","thỏa thuận mức dịch vụ (Service Level Agreement)","We stayed within the SLA.",["meet the SLA","breach the SLA"],"neutral"),
 ("recurrence","noun","sự tái diễn","These steps prevent a recurrence.",["prevent recurrence"],"formal")])
