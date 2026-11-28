from lib import unit, choose, fill, rewrite, topic

unit("B1-T-01","B1","tense",1,"Past Simple vs Present Perfect",
 "Choose the right tense for status updates.",
 "Có mốc đã qua (yesterday, last week, at 3pm, on Monday) → Past Simple. Không có mốc, quan trọng là kết quả bây giờ → Present Perfect. Khi có mốc đã qua, dùng Past Simple; already thường đi với Present Perfect (tiếng Anh-Mỹ vẫn hay dùng Past Simple + already).",
 ["Finished time → I fixed it yesterday.","No time, result now → I've fixed it.","Question about now → Have you merged it?"],
 ["I've fixed the bug, so you can test it now.","I fixed it yesterday and deployed it this morning.","Have you seen the new design?","We released 2.0 last month."],
 [("I have fixed it yesterday.","I fixed it yesterday.","Có yesterday → Past Simple."),("We already deploy the fix yesterday.","We deployed the fix yesterday.","Có mốc đã qua; bỏ already, dùng Past Simple."),("Did you finish the doc? It's needed now.","Have you finished the doc? We need it now.","Tiếng Anh-Anh chuẩn dùng Present Perfect khi hỏi kết quả hiện tại; tiếng Anh-Mỹ chấp nhận Did you finish…?")],
 "Write a status update: one thing done today (no time) and one thing done yesterday.",
 [choose("I ___ the hotfix at 8 this morning.",["deployed","have deployed","deploy"],"deployed","Có giờ cụ thể đã qua → Past Simple."),
  choose("Good news: I ___ the root cause.",["have found","find","was finding"],"have found","Kết quả quan trọng bây giờ, không mốc → Present Perfect."),
  rewrite("Fix the tense.","I have finished the migration last Friday.","I finished the migration last Friday.","last Friday là mốc đã qua → Past Simple.")])

unit("B1-T-02","B1","tense",2,"Present Perfect Continuous",
 "Say how long you have been working on something.",
 "have/has been + V-ing cho việc bắt đầu trong quá khứ và vẫn đang tiếp diễn; nhấn mạnh thời lượng với for / since.",
 ["have / has been + verb-ing + for (duration)","… since + start point"],
 ["I've been working on this bug since Monday.","We've been waiting for the client's reply for three days.","She's been testing the payment flow all morning."],
 [("I'm working on it since Monday.","I've been working on it since Monday.","Bắt đầu từ Monday và vẫn đang làm → have been + V-ing."),("I've been work on it for 2 days.","I've been working on it for 2 days.","been + V-ing."),("since 3 days","for 3 days","Khoảng thời gian dùng for; mốc bắt đầu dùng since.")],
 "Tell your lead how long you've been on a blocker.",
 [choose("We ___ for the API key since Tuesday.",["have been waiting","are waiting","waited"],"have been waiting","Bắt đầu từ Tuesday, vẫn đang chờ → Present Perfect Continuous."),
  fill("I've been debugging this ___ two hours.","for","Khoảng thời gian → for."),
  fill("She's been on leave ___ last Friday.","since","Mốc bắt đầu → since.")])

unit("B1-T-03","B1","tense",3,"Future: will vs going to vs present continuous",
 "Talk about plans, arrangements and promises at work.",
 "going to: kế hoạch, ý định. Present Continuous: sắp xếp đã chốt (có lịch, có người). will: quyết định tức thì, lời hứa, dự đoán. Với client, will thường dùng cho cam kết: We'll send it by Friday.",
 ["going to + verb (intention)","am/is/are + verb-ing (fixed arrangement)","will + verb (promise, decision now)"],
 ["We're going to split the service next quarter.","I'm meeting the client at 3 tomorrow.","Don't worry, I'll send the report by Friday."],
 [("I will meet the client tomorrow at 3, it's booked.","I'm meeting the client tomorrow at 3.","Lịch đã chốt → Present Continuous."),("We going to release on Monday.","We're going to release on Monday.","Thiếu are.")],
 "Promise a client a delivery date in one sentence.",
 [choose("The demo is in the calendar: we ___ it on Thursday.",["are presenting","presented","have presented"],"are presenting","Sắp xếp đã chốt → Present Continuous."),
  rewrite("Make it a clear promise to a client.","Maybe we send the report Friday.","We'll send the report by Friday.","Lời hứa → will; mốc → by Friday.",["We will send the report by Friday.","We'll send you the report by Friday.","We will send you the report by Friday."],"client")])

unit("B1-T-04","B1","tense",4,"Passive: present and past",
 "Describe what happened to systems without blaming people.",
 "be + V3 khi hành động quan trọng hơn người làm, hoặc khi không muốn đổ lỗi. Present: is/are + V3. Past: was/were + V3.",
 ["is / are + past participle","was / were + past participle","… by + agent (optional)"],
 ["The bug was introduced in version 2.3.","All requests are logged.","The database was restored at 02:10."],
 [("The bug was introduce in 2.3.","The bug was introduced in 2.3.","Cần V3: introduced."),("Linh broke the build.","The build was broken by a recent commit.","Câu đúng ngữ pháp nhưng đổ lỗi cá nhân; bị động giúp trung lập.")],
 "Describe an incident in two sentences without naming who caused it.",
 [choose("The issue ___ in last night's release.",["was fixed","fixed","has fix"],"was fixed","Bị động quá khứ: was + V3."),
  rewrite("Rewrite in the passive, no blame.","Minh deleted the config file by mistake.","The config file was deleted by mistake.","Bị động, bỏ tên người.")])

unit("B1-T-05","B1","tense",5,"First and second conditional",
 "Talk about likely and unlikely outcomes.",
 "Loại 1 (có thể xảy ra): If + Present, will + V. Loại 2 (giả định, ít khả năng): If + Past, would + V. Không dùng will trong mệnh đề If.",
 ["If + present, … will + verb","If + past, … would + verb"],
 ["If the tests pass, we'll deploy tonight.","If we had more time, we would rewrite this module."],
 [("If the tests will pass, we deploy.","If the tests pass, we'll deploy.","Không dùng will sau If."),("If I have time, I would help.","If I have time, I'll help.","Có thể xảy ra → loại 1.")],
 "Explain to your lead what happens if a dependency is late.",
 [choose("If the client ___ today, we'll start tomorrow.",["approves","will approve","approved"],"approves","Mệnh đề If loại 1 dùng Present."),
  fill("If we ___ (have) a bigger team, we would ship faster.","had","Loại 2: If + Past.")])

unit("B1-T-06","B1","tense",6,"used to",
 "Talk about how things were before.",
 "used to + V: thói quen/trạng thái trước đây, nay không còn. Phủ định didn't use to.",
 ["used to + verb","didn't use to + verb"],
 ["We used to deploy manually.","I didn't use to write tests, but now I do."],
 [("We use to deploy manually.","We used to deploy manually.","Khẳng định dùng used to."),("I'm used to deploy manually before.","I used to deploy manually.","be used to + V-ing nghĩa khác: quen với.")],
 "Describe one thing your team used to do differently.",
 [fill("We ___ (used to / use) Jenkins, but now we use GitHub Actions.","used to use","Trước đây, nay không còn → used to + V.",["used"])])

unit("B1-PT-01","B1","pattern",1,"Could you please + verb…?",
 "Make a polite request to a client or manager.",
 "Lịch sự, chuẩn mực khi nhờ client. Thêm thời hạn mềm: by Friday / when you have a moment.",
 ["Could you please + verb + object (+ by + time)?"],
 ["Could you please confirm the scope by Friday?","Could you please verify the fix on staging?"],
 [("You can check at the link.","Could you please check it using the link below?","Với client, câu nhờ nên ở dạng câu hỏi lịch sự.")],
 "Ask a client to confirm something.",
 [rewrite("Make it client-safe.","you can check the fix at the link","Could you please check the fix using the link below?","Dùng Could you please…?",["Could you please verify the fix using the link below?","Could you please check the fix here: [link]?"],"client"),
  choose("Could you please ___ the test credentials by Wednesday?",["share","to share","sharing"],"share","Sau Could you please dùng V nguyên mẫu.")],
 audience=["client","manager"])

unit("B1-PT-02","B1","pattern",2,"I've been + V-ing + for / since",
 "Explain time spent on a task.",
 "Báo cáo thời gian đã dành cho một việc vẫn đang làm. Kết hợp với kết quả: … and I've found …",
 ["I've been + verb-ing + (object) + for / since …"],
 ["I've been working on the payment bug since Monday.","We've been testing the new flow for two days."],
 [("I work on it since Monday.","I've been working on it since Monday.","Việc kéo dài đến nay.")],
 "Tell your lead how long you've been working on a task, and what you found.",
 [rewrite("Make it natural.","I am investigate this from yesterday.","I've been investigating this since yesterday.","have been + V-ing + since.",["I have been investigating this since yesterday."])],
 audience=["manager","teammate"])

unit("B1-PT-03","B1","pattern",3,"Sorry for + V-ing / Apologies for + noun",
 "Apologise naturally, with the right level of formality.",
 "Teammate: Sorry for the late reply. Client: Apologies for the delayed response / Apologies for any inconvenience. Nhớ mạo từ the.",
 ["Sorry for + the + noun / verb-ing","Apologies for + the / any + noun"],
 ["Sorry for the late reply!","Apologies for the delayed response.","Apologies for any inconvenience this may have caused."],
 [("Sorry for late reply.","Sorry for the late reply.","Thiếu mạo từ the."),("Sorry for reply late.","Sorry for replying late.","Sau for dùng V-ing.")],
 "Apologise to a client for a slow answer.",
 [rewrite("Make it client-safe.","Sorry for late reply.","Apologies for the delayed response.","Với client: Apologies for + the + noun.",["Apologies for the late reply."],"client"),
  fill("Sorry for ___ (miss) the stand-up.","missing","Sau for dùng V-ing.")],
 audience=["client","teammate"])

unit("B1-PT-04","B1","pattern",4,"Quick update: …",
 "Open a status message clearly.",
 "Mở đầu tin nhắn trạng thái: Quick update / Just a quick update on … Sau đó: đã làm gì, tiếp theo, cần gì.",
 ["Quick update on + topic: done … / next … / need …"],
 ["Quick update on the login issue: the fix is on staging, and I'll deploy it after QA.","Just a quick update: we're on track for Friday."],
 [("Update: I'm doing.","Quick update: I'm still working on the export bug.","Nói rõ việc gì, trạng thái gì.")],
 "Post an end-of-day update with done / next / need.",
 [rewrite("Make it a clear update.","about login bug, fix done, deploy later after QA","Quick update on the login bug: the fix is done, and I'll deploy it after QA.","Mở đầu Quick update on…, nêu trạng thái và bước tiếp.")],
 audience=["manager","teammate","client"])

unit("B1-PT-05","B1","pattern",5,"I'm not sure if / whether …",
 "Say you are unsure, without sounding weak.",
 "Thể hiện chưa chắc chắn một cách chuyên nghiệp, kèm hành động: I'm not sure if …, so I'll check and get back to you.",
 ["I'm not sure if / whether + clause, so I'll …"],
 ["I'm not sure if this affects iOS, so I'll test it today.","I'm not sure whether the client has approved it."],
 [("I don't sure.","I'm not sure.","Dùng be not sure, không dùng don't sure.")],
 "Answer a question you can't fully answer yet.",
 [fill("I'm not ___ whether the API supports pagination.","sure","I'm not sure whether …")])

unit("B1-PT-06","B1","pattern",6,"It looks like + clause",
 "Share a first finding carefully.",
 "Diễn đạt nhận định ban đầu, chưa khẳng định chắc: It looks like the cache is the problem.",
 ["It looks like + clause"],
 ["It looks like the cache isn't cleared after login.","It looks like the client is using an old version."],
 [("It looks like the cache is problem.","It looks like the cache is the problem.","Thiếu mạo từ the.")],
 "Share a first guess about a bug's cause.",
 [rewrite("Make it a careful finding.","Cache is wrong 100%.","It looks like the cache is the problem.","Dùng It looks like để thận trọng.")])

topic("B1","T1","Testing and bugs",[
 ("flaky","adjective","lúc pass lúc fail, không ổn định","The login test is flaky; we're looking into it.",["flaky test"],"neutral"),
 ("reproduce","verb","tái hiện (lỗi)","I can't reproduce it on my machine.",["reproduce a bug","can't reproduce"],"neutral"),
 ("regression","noun","lỗi hồi quy: chức năng đang chạy tốt bị hỏng sau một thay đổi mới","This looks like a regression from 2.3.",["regression test"],"neutral"),
 ("workaround","noun","cách tạm thời","There's a workaround: clear the cache.",["find a workaround","temporary workaround"],"neutral"),
 ("root cause","noun","nguyên nhân gốc","We found the root cause.",["find the root cause"],"neutral"),
 ("edge case","noun","trường hợp biên","Empty input is an edge case.",["handle an edge case"],"neutral"),
 ("blocker","noun","vấn đề chặn tiến độ","The missing API key is a blocker.",["a blocker for QA"],"neutral"),
 ("priority","noun","mức ưu tiên","This bug is high priority.",["high priority","set the priority"],"neutral")])
topic("B1","T2","Deploys and releases",[
 ("deploy","verb","triển khai","We'll deploy after QA.",["deploy to staging","deploy to production"],"neutral"),
 ("roll back","verb","quay lại bản trước","The deploy failed, so we rolled it back.",["roll back a release"],"neutral"),
 ("release","noun","bản phát hành","The next release is on Monday.",["release notes","release date"],"neutral"),
 ("staging","noun","môi trường thử nghiệm","It works on staging.",["on staging","staging server"],"neutral"),
 ("production","noun","môi trường thật","Don't test on production.",["in production","production issue"],"neutral"),
 ("hotfix","noun","bản sửa gấp","We shipped a hotfix last night.",["ship a hotfix"],"neutral"),
 ("downtime","noun","thời gian ngừng hoạt động","There will be 10 minutes of downtime.",["planned downtime","no downtime"],"neutral"),
 ("changelog","noun","nhật ký thay đổi","See the changelog for details.",["update the changelog"],"neutral")])
topic("B1","T3","Meetings and planning",[
 ("sprint","noun","giai đoạn phát triển ngắn","This sprint ends on Friday.",["sprint planning","this sprint"],"neutral"),
 ("estimate","noun","ước lượng","My estimate is two days.",["give an estimate","rough estimate"],"neutral"),
 ("scope","noun","phạm vi công việc","That's out of scope.",["in scope","out of scope","scope change"],"neutral"),
 ("deadline","noun","hạn chót","The deadline is next Friday.",["meet a deadline","tight deadline"],"neutral"),
 ("backlog","noun","danh sách việc tồn","I added it to the backlog.",["product backlog"],"neutral"),
 ("on track","phrase","đúng tiến độ","We're on track for Friday.",["on track for"],"neutral"),
 ("capacity","noun","năng lực, thời gian có thể nhận","We don't have capacity this sprint.",["team capacity"],"neutral"),
 ("retro","noun","buổi họp nhìn lại","Let's discuss it in the retro.",["sprint retro"],"casual")])

topic("B1","T4","Priorities and follow-up",[
 ("prioritise","verb","ưu tiên","We should prioritise the login bug.",["prioritise work"],"neutral"),
 ("roadmap","noun","lộ trình sản phẩm","It's on the Q3 roadmap.",["product roadmap"],"neutral"),
 ("impact","noun","ảnh hưởng","The impact was limited to EU users.",["customer impact","minimise impact"],"neutral"),
 ("timeline","noun","mốc thời gian, tiến độ","Can you share the timeline?",["project timeline","incident timeline"],"neutral"),
 ("action item","noun","việc cần làm sau họp","Each action item has an owner.",["assign an action item"],"neutral"),
 ("owner","noun","người phụ trách","Who's the owner of this ticket?",["ticket owner"],"neutral"),
 ("update","noun","cập nhật tình hình","I'll send an update tomorrow.",["status update","quick update"],"neutral"),
 ("reminder","noun","lời nhắc","Just a friendly reminder about the demo.",["send a reminder"],"neutral")])
