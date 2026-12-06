"""Customer ticket templates (English and Korean) and fictional customer name parts.

Each template is a ``(subject, body)`` pair filled with ``str.format_map`` from the per-ticket context.
Pools: ``learn_en``/``learn_ko`` are used in the learn segment; ``validate_en``/``validate_ko`` hold phrasing that never
appears in the learn segment. Bodies describe symptoms only, never the root cause id.
"""

from __future__ import annotations

T = tuple[str, str]

TEMPLATES: dict[str, dict[str, list[T]]] = {
    "webhook_clock_skew": {
        "learn_en": [
            ("Webhook deliveries failing with 400 from our endpoint",
             "Since {since_en}, most webhook events to {endpoint_host} are marked as failed in the dashboard. Our endpoint "
             "returns HTTP 400 and our logs show the signature check rejecting the requests. We have not rotated the signing "
             "secret and the handler code has not changed in weeks. Orders stay in pending because we never see the payment "
             "confirmations."),
            ("Signature verification errors on webhooks",
             "Our webhook handler started throwing signature verification exceptions on {since_en}. It is not every event, but "
             "roughly {fail_pct}% of deliveries fail and Ledgerline keeps retrying them. The secret in our configuration matches "
             "the one shown in the dashboard. Could you check what is going wrong?"),
            ("Payment events not processed, endpoint returns 400",
             "We rely on charge.succeeded events to fulfil orders, and since {since_en} many of them are rejected by our endpoint "
             "at {endpoint_host}. The 400 comes from the verify call of the Ledgerline SDK. We moved the handler to new virtual "
             "machines last week; otherwise nothing changed. Please advise how to get the events through."),
        ],
        "learn_ko": [
            ("웹훅 서명 검증 실패로 이벤트가 처리되지 않습니다",
             "{since_ko}부터 대시보드에서 웹훅 전송 대부분이 실패로 표시됩니다. 저희 엔드포인트({endpoint_host})가 HTTP 400을 "
             "반환하고, 로그에는 서명 검증 단계에서 요청을 거부했다고 남아 있습니다. 서명 시크릿은 바꾸지 않았고 코드도 그대로입니다. "
             "결제 완료 이벤트를 받지 못해 주문이 대기 상태로 남아 있으니 확인 부탁드립니다."),
        ],
        "validate_en": [],
        "validate_ko": [],
    },
    "webhook_sig_v2_required": {
        "learn_en": [
            ("Webhook signature checks failing for every event",
             "Starting {since_en}, every webhook event to {endpoint_host} fails our signature check and the endpoint answers "
             "with 400. Nothing changed in our deployment and the signing secret is the one shown in the dashboard. We already "
             "confirmed the server clocks are synchronised. Fulfilment is blocked until this is fixed."),
            ("All webhook deliveries rejected with 400",
             "Since {since_en} our webhook endpoint has rejected all Ledgerline deliveries with HTTP 400 from the signature "
             "verification step. Earlier this month the same handler worked without problems. We re-entered the secret but "
             "the result is the same."),
            ("Signature mismatch on webhooks this week",
             "Our integration reports a signature mismatch for each incoming Ledgerline event since {since_en}. The failures "
             "affect 100% of traffic, not just some events. The server library we use has been stable for a long time and we "
             "have not upgraded it. Could you help us find the cause?"),
        ],
        "learn_ko": [],
        "validate_en": [
            ("Webhook events no longer pass verification",
             "None of the events Ledgerline sends to {endpoint_host} pass verification anymore; our handler logs a signature "
             "mismatch and returns 400. This began on {since_en} without any release on our side. Please tell us what we need "
             "to change."),
        ],
        "validate_ko": [
            ("모든 웹훅 이벤트가 서명 불일치로 거부됩니다",
             "{since_ko}부터 저희 엔드포인트로 오는 모든 웹훅 이벤트가 서명 불일치로 거부되고 있습니다. 서버 시간은 동기화되어 "
             "있고 시크릿도 대시보드 값과 같습니다. 그 전까지는 문제없이 동작했고 저희 쪽 배포도 없었습니다. 해결 방법을 안내해 "
             "주세요."),
        ],
    },
    "webhook_tls_cert_expired": {
        "learn_en": [
            ("Webhook events not reaching our server",
             "Since {since_en} the dashboard shows our webhook endpoint {endpoint_host} as failing, but our application logs "
             "show no incoming requests at all. Payments go through; we just never get the events. We did not change the "
             "endpoint URL."),
            ("Webhook endpoint marked as failing",
             "We received an email that our webhook endpoint is failing and that events will be dropped after three days of "
             "retries. The server at {endpoint_host} is up and passes our internal health checks. Please tell us why the "
             "deliveries fail."),
            ("Missing refund and charge events",
             "Our accounting sync depends on refund and charge events, and nothing has arrived since {since_en}. The delivery "
             "attempts list shows errors without a response code. The handler itself has not been touched in a month."),
        ],
        "learn_ko": [
            ("웹훅 이벤트가 서버에 도착하지 않습니다",
             "{since_ko}부터 대시보드에서 웹훅 엔드포인트({endpoint_host})가 실패 상태로 표시됩니다. 그런데 저희 애플리케이션 "
             "로그에는 들어온 요청이 하나도 없습니다. 결제는 정상 처리되지만 이벤트만 받지 못하고 있습니다. 엔드포인트 주소는 "
             "바꾸지 않았습니다."),
        ],
        "validate_en": [
            ("No webhook traffic since {since_en}",
             "Ledgerline reports that deliveries to {endpoint_host} fail with no HTTP status, yet our load balancer shows the "
             "service as healthy. We have no record of requests from Ledgerline since {since_en}. Could you check what error "
             "you see when connecting?"),
        ],
        "validate_ko": [
            ("웹훅 전송 실패 알림을 받았습니다",
             "웹훅 엔드포인트가 계속 실패하고 있어 3일 후 이벤트가 삭제된다는 메일을 받았습니다. 서버는 정상 동작 중이고 내부 "
             "헬스 체크도 통과합니다. {since_ko} 이후 Ledgerline에서 온 요청 기록이 없습니다. 어떤 오류가 나는지 알려 주실 수 "
             "있을까요?"),
        ],
    },
    "webhook_ip_allowlist_stale": {
        "learn_en": [
            ("Webhooks stopped arriving",
             "Since {since_en} no webhook events reach {endpoint_host}. The dashboard shows the attempts as timed out. Our "
             "endpoint is healthy and our own monitoring reaches it without problems."),
            ("Webhook delivery timeouts",
             "Every webhook attempt in the dashboard ends in a timeout since {since_en}. We have not deployed anything to the "
             "receiver and its response time is under 100 ms. Our infrastructure team confirms the service is reachable from "
             "the internet."),
            ("Order confirmations delayed by webhook failures",
             "Customers pay successfully, but our system never marks the orders as paid because webhooks are not getting "
             "through. Delivery attempts to {endpoint_host} fail since {since_en} without any response code. We checked the "
             "TLS certificate and it is valid until next year."),
        ],
        "learn_ko": [
            ("웹훅 전송이 시간 초과로 실패합니다",
             "{since_ko}부터 웹훅 이벤트가 {endpoint_host}에 전혀 도착하지 않고, 대시보드에는 시간 초과로 표시됩니다. "
             "엔드포인트는 정상이고 내부 모니터링에서도 접속이 잘 됩니다. 결제는 완료되는데 주문 상태가 바뀌지 않아 고객 문의가 "
             "늘고 있습니다."),
        ],
        "validate_en": [
            ("Ledgerline events time out before reaching us",
             "We see no inbound Ledgerline traffic since {since_en}, while the dashboard lists each delivery as a timeout. Our "
             "endpoint answers other partners' callbacks normally. Can you confirm where the requests are being dropped?"),
        ],
        "validate_ko": [
            ("웹훅이 도착하지 않고 대시보드에는 타임아웃으로 나옵니다",
             "{since_ko} 이후 Ledgerline 웹훅이 한 건도 들어오지 않았습니다. 다른 결제사 콜백은 같은 서버에서 정상적으로 받고 "
             "있습니다. 요청이 어디에서 막히는지 확인 부탁드립니다."),
        ],
    },
    "api_key_missing_scope": {
        "learn_en": [
            ("403 errors when {scope_action}",
             "Our backend started getting 403 responses from the Ledgerline API on {since_en} when {scope_action}. Other calls "
             "from the same integration, such as listing charges, still work. We switched this service to a new key recently "
             "as part of a security review. Can you tell us why these requests are refused?"),
            ("API requests refused for one service",
             "One of our services receives 'The request could not be authorized' for {scope_path} since {since_en}. The key is "
             "active in the dashboard and other services are unaffected. We need this fixed before tonight's batch run."),
            ("Permission error from the API",
             "We get HTTP 403 permission errors on {scope_path} from our reconciliation worker. The worker uses a key our "
             "security team created for it on {since_en}. Read requests succeed, so the key itself seems valid."),
        ],
        "learn_ko": [
            ("특정 API 호출만 403 오류가 납니다",
             "{since_ko}부터 {scope_action_ko} 요청에서 Ledgerline API가 403을 반환합니다. 같은 서비스에서 결제 내역 조회 같은 "
             "다른 호출은 정상입니다. 최근 보안 점검 때문에 이 서비스에 새 키를 발급해 적용했습니다. 왜 요청이 거부되는지 알려 "
             "주세요."),
        ],
        "validate_en": [
            ("Write calls rejected, reads fine",
             "Our integration can read data from Ledgerline, but every {scope_path} call fails with 403 since {since_en}. The "
             "dashboard shows the key as active. What do we need to adjust?"),
        ],
        "validate_ko": [
            ("조회는 되는데 생성 요청만 거부됩니다",
             "Ledgerline API에서 조회 요청은 성공하는데 {scope_path} 요청은 {since_ko}부터 계속 403으로 거부됩니다. 대시보드에서 "
             "키 상태는 활성입니다. 무엇을 바꿔야 하는지 안내 부탁드립니다."),
        ],
    },
    "api_key_roll_expired": {
        "learn_en": [
            ("Sudden 401 errors on some servers",
             "From {since_en}, part of our servers get 401 authentication errors on every Ledgerline request. Other servers in "
             "the same cluster work fine. Nothing was deployed today. This is blocking checkout for some customers."),
            ("Authentication failures after key maintenance",
             "We did some key maintenance in the dashboard a few days ago and everything kept working, but since {since_en} our "
             "worker fleet gets 'The request could not be authorized'. The new key works when we test it manually. Why did the "
             "old setup stop working now?"),
            ("API returning 401 for part of our checkout traffic",
             "Our checkout service shows errors because the Ledgerline API answers 401 since {since_en}. About {err_share}% of "
             "requests fail, the rest succeed. We need this resolved urgently."),
        ],
        "learn_ko": [
            ("일부 서버에서만 401 인증 오류가 발생합니다",
             "{since_ko}부터 일부 서버에서 Ledgerline API 요청이 모두 401 인증 오류로 실패합니다. 같은 클러스터의 다른 서버는 "
             "정상입니다. 오늘 배포한 것은 없습니다. 일부 고객의 결제가 막혀 있어 급히 확인 부탁드립니다."),
        ],
        "validate_en": [
            ("Authentication errors on a subset of hosts",
             "Requests from a subset of our hosts are rejected as unauthorized since {since_en}, while the rest succeed. We "
             "changed credentials earlier in the week and believed the rollout was complete. Could you check which key is being "
             "rejected?"),
        ],
        "validate_ko": [
            ("인증 오류가 서버마다 다르게 발생합니다",
             "{since_ko}부터 일부 호스트의 요청만 인증 실패로 거부되고 나머지는 성공합니다. 이번 주 초에 자격 증명 관련 작업을 "
             "했지만 모두 반영된 줄 알았습니다. 어떤 키가 거부되고 있는지 확인해 주실 수 있을까요?"),
        ],
    },
    "api_region_host_mismatch": {
        "learn_en": [
            ("All API calls failing with 401",
             "Since {since_en} every request from our backend to the Ledgerline API fails with 401. Our keys are unchanged and "
             "still show as active in the dashboard. We recently completed some account paperwork with your team but did not "
             "change any code."),
            ("Authentication errors although the key looks fine",
             "We get 'The request could not be authorized' for all API calls since {since_en}. The dashboard works normally and "
             "the key is listed as active. Creating a new key did not help."),
            ("Checkout down: Ledgerline API answers 401",
             "Our checkout cannot create charges because the API responds 401 to every call since {since_en}. We use the key "
             "from the dashboard without modification. Our compliance team finished a data request with Ledgerline last week, "
             "in case that matters."),
        ],
        "learn_ko": [
            ("모든 API 요청이 401로 실패합니다",
             "{since_ko}부터 저희 백엔드에서 보내는 모든 Ledgerline API 요청이 401로 실패합니다. 키는 바꾸지 않았고 대시보드에서도 "
             "활성 상태입니다. 새 키를 만들어 봤지만 결과가 같습니다. 대시보드는 정상적으로 열립니다."),
        ],
        "validate_en": [
            ("Every request unauthorized even with a fresh key",
             "No API request from our side has succeeded since {since_en}; each one returns 401. Generating a fresh key in the "
             "dashboard changes nothing. Our legal team recently signed a contract addendum with Ledgerline; nothing else "
             "changed."),
        ],
        "validate_ko": [
            ("새 키로도 인증이 되지 않습니다",
             "{since_ko} 이후 저희 쪽에서 보낸 API 요청이 전부 401을 받습니다. 대시보드에서 새 키를 발급해 써도 마찬가지입니다. "
             "최근 계약 내용 변경 외에는 바뀐 것이 없습니다."),
        ],
    },
    "charge_retry_no_idempotency": {
        "learn_en": [
            ("Customer charged twice for one order",
             "A customer of ours was charged {amount_disp} twice for order {order} on {date_en}. Our system only has one order "
             "record. We need to understand how the second charge was created, and we want to refund it."),
            ("Duplicate charges during a busy period",
             "During a traffic spike on {date_en}, several customers saw two identical charges on their cards. Our logs show "
             "that some requests to Ledgerline timed out at that time. We want to stop this from happening again."),
            ("Two charges for the same purchase",
             "A customer sent a bank statement showing two charges of {amount_disp} from us on {date_en}. In the dashboard we "
             "can see both charges as succeeded. Please help us find out why this happened."),
        ],
        "learn_ko": [
            ("한 주문에 결제가 두 번 되었습니다",
             "{date_ko}에 주문 {order} 하나에 대해 고객 카드로 {amount_disp}이 두 번 결제되었습니다. 저희 시스템에는 주문이 한 "
             "건만 있습니다. 두 번째 결제가 어떻게 생겼는지 알고 싶고 환불도 필요합니다."),
        ],
        "validate_en": [
            ("Same amount taken twice on one checkout",
             "Our dashboard lists two successful charges of {amount_disp} a second apart for a single checkout on {date_en}. "
             "Only one confirmation page was shown to the buyer. How can a single checkout produce two charges?"),
        ],
        "validate_ko": [
            ("같은 금액이 1초 간격으로 두 번 결제되었습니다",
             "{date_ko}에 결제 한 번에 {amount_disp}짜리 결제가 1초 간격으로 두 건 성공 처리되었습니다. 고객 화면에는 완료 "
             "페이지가 한 번만 나왔습니다. 어떻게 이런 일이 생기는지 확인 부탁드립니다."),
        ],
    },
    "subscription_proration_overlap": {
        "learn_en": [
            ("Customer billed twice after an upgrade",
             "A subscriber upgraded from {plan_a} to {plan_b} on {date_en} and was billed twice on the same day. They are asking "
             "for a refund of the duplicate. We used the plan change endpoint as described in the documentation."),
            ("Double invoice on plan change",
             "When customers change plans in the middle of the month, they receive two invoices on the same day. One is smaller "
             "and one is the full price of the new plan. Customers think they have been charged twice."),
            ("Unexpected second charge on a subscription",
             "One of our subscribers sees two charges from us dated {date_en}: one of {prorate_disp} and one of {full_disp}. "
             "They changed their plan only once. Can you explain what happened?"),
        ],
        "learn_ko": [
            ("요금제 변경 후 두 번 청구되었습니다",
             "고객이 {date_ko}에 {plan_a}에서 {plan_b}로 요금제를 올렸는데 같은 날 두 번 청구되었습니다. 고객은 중복 청구된 "
             "금액을 환불해 달라고 합니다. 저희는 문서대로 요금제 변경 API를 사용했습니다."),
        ],
        "validate_en": [
            ("Two invoices issued on the day of a plan switch",
             "Each time a subscriber switches plans, our billing emails show two paid invoices with the same date: a partial "
             "one and a full one. Our support inbox is full of double-charge complaints. What are we doing wrong?"),
        ],
        "validate_ko": [
            ("요금제 전환 날 인보이스가 두 장 발행됩니다",
             "구독 고객이 요금제를 바꾸면 같은 날짜로 금액이 다른 결제 완료 인보이스가 두 장 발행됩니다. 고객들은 이중 결제라고 "
             "문의하고 있습니다. 설정에 문제가 있는지 확인 부탁드립니다."),
        ],
    },
    "card_authorization_hold": {
        "learn_en": [
            ("Customer sees two charges but we charged once",
             "A customer reports two charges of {amount_disp} from us on {date_en}. In the dashboard we see only one successful "
             "charge. They are upset and want the second one refunded, but there is nothing to refund."),
            ("Duplicate entry on a customer card",
             "Several customers say their banking app shows our charge twice. Our records and the Ledgerline dashboard show a "
             "single payment for each of them. We do not know what the second entry is."),
            ("Second line on a bank statement",
             "A buyer's bank shows a second {amount_disp} item from our store on {date_en}, marked as pending. Our dashboard has "
             "one charge only. How should we answer the buyer?"),
        ],
        "learn_ko": [
            ("고객 카드에 결제가 두 번 보인다고 합니다",
             "{date_ko}에 고객이 저희 가게에서 {amount_disp}이 두 번 결제되었다고 연락했습니다. 대시보드에는 성공한 결제가 한 건만 "
             "있습니다. 환불할 결제가 없는데 고객에게 어떻게 안내해야 할까요?"),
        ],
        "validate_en": [
            ("Banking app shows a duplicate we cannot find",
             "A shopper's banking app lists two {amount_disp} entries from us on {date_en}, but Ledgerline has only one charge "
             "for them. We would like to explain the second entry correctly."),
        ],
        "validate_ko": [
            ("대시보드에 없는 결제가 고객 카드에 있습니다",
             "고객 카드 앱에 저희 결제가 {amount_disp}씩 두 건 보인다고 합니다. Ledgerline 대시보드에는 한 건만 있습니다. 나머지 "
             "한 건이 무엇인지 알려 주세요."),
        ],
    },
    "payout_bank_verification": {
        "learn_en": [
            ("Payout did not arrive",
             "We expected a payout of about {payout_disp} on {date_en}, and nothing arrived in our bank account. The balance in "
             "the dashboard keeps growing. We need the funds for supplier payments this week."),
            ("Payouts stopped",
             "We have not received any payout since {since_en}. Sales continue normally. Our finance team updated some banking "
             "details recently."),
            ("Missing settlement",
             "Our daily settlement from Ledgerline has not reached our bank since {since_en}. The balance in the dashboard is "
             "{payout_disp} and rising. Is there a problem with our account?"),
        ],
        "learn_ko": [
            ("정산금이 입금되지 않았습니다",
             "{since_ko} 이후로 Ledgerline 정산금이 은행 계좌에 들어오지 않았습니다. 판매는 정상적으로 이루어지고 대시보드 잔액은 "
             "계속 늘고 있습니다. 최근 재무팀에서 정산 계좌 정보를 바꾼 적이 있습니다."),
        ],
        "validate_en": [
            ("Balance builds up, no transfers to the bank",
             "The available balance in our account is now {payout_disp}, yet no transfer has reached our bank since {since_en}. "
             "Could you tell us what is holding the payouts?"),
        ],
        "validate_ko": [
            ("잔액은 쌓이는데 출금이 안 됩니다",
             "계정 잔액이 {payout_disp}까지 쌓였는데 {since_ko} 이후 은행으로 이체된 금액이 없습니다. 정산이 멈춘 이유를 알려 "
             "주세요."),
        ],
    },
    "payout_rolling_reserve": {
        "learn_en": [
            ("Payout lower than expected",
             "Our payout on {date_en} was {payout_paid_disp}, while our sales for the period were much higher. We cannot "
             "reconcile the difference. Please explain where the rest of the money is."),
            ("Payouts reduced without notice",
             "Since {since_en}, every payout is roughly {reserve_pct}% smaller than our net sales. We did not change our pricing "
             "or plan. Our accountant needs an explanation."),
            ("Part of our funds missing from a payout",
             "The payout that arrived on {date_en} is short by about {reserve_disp} compared to our sales report. We had a few "
             "customer disputes last month, but they were small. What happened to the remaining amount?"),
        ],
        "learn_ko": [
            ("정산 금액이 예상보다 적습니다",
             "{date_ko}에 들어온 정산금이 {payout_paid_disp}에 그쳐 같은 기간 매출보다 크게 적습니다. 요금제나 수수료 조건은 바꾸지 "
             "않았습니다. 차액이 어디로 갔는지 설명 부탁드립니다."),
        ],
        "validate_en": [
            ("Settlements consistently short",
             "Since {since_en}, each settlement lands about {reserve_pct}% below what our reports predict. Fees alone do not "
             "explain it. Where is the difference going?"),
        ],
        "validate_ko": [
            ("정산 금액이 매번 일정 비율만큼 적게 들어옵니다",
             "{since_ko}부터 정산금이 매번 매출 대비 약 {reserve_pct}% 적게 들어옵니다. 수수료만으로는 설명되지 않습니다. 차액이 "
             "어디에 있는지 알려 주세요."),
        ],
    },
    "payout_negative_balance": {
        "learn_en": [
            ("No payout this week",
             "We have not received any payout since {since_en}, even though we keep processing payments every day. Our bank "
             "details have not changed. Please check our account."),
            ("Payout missing after a busy refund period",
             "Our expected payout for {date_en} never arrived. Sales are normal. Last week we processed a large batch of returns "
             "for a product recall."),
            ("Where are our funds?",
             "The dashboard shows new charges every day, but no payout has been created since {since_en}. We need to know when "
             "the next payout will arrive."),
        ],
        "learn_ko": [
            ("정산금이 생성되지 않습니다",
             "{since_ko} 이후 매일 결제가 들어오는데도 정산이 한 건도 생성되지 않았습니다. 정산 계좌 정보는 바꾸지 않았습니다. 다음 "
             "정산이 언제 들어오는지 알려 주세요."),
        ],
        "validate_en": [
            ("Sales continue but payouts have paused",
             "We process charges daily, yet no payout has been scheduled since {since_en}. Our bank account and its verification "
             "status have not changed. What is preventing the payouts?"),
        ],
        "validate_ko": [
            ("결제는 들어오는데 정산이 없습니다",
             "{since_ko}부터 결제는 계속 들어오지만 정산 예정 내역이 비어 있습니다. 은행 계좌는 그대로입니다. 정산이 멈춘 이유를 "
             "알려 주세요."),
        ],
    },
}

# One ticket per unknown cause; the language is fixed per cause.
UNKNOWN_TEMPLATES: dict[str, tuple[str, T]] = {
    "unknown_webhook_payload_too_large": ("en", (
        "Some webhook events fail, others succeed",
        "Since {since_en}, part of the webhook deliveries to {endpoint_host} fail while the rest arrive fine. The failing ones "
        "seem to be invoice-related events. Our handler code has not changed. Can you tell us why only some events fail?")),
    "unknown_webhook_redirect": ("ko", (
        "웹훅이 모두 실패로 표시됩니다",
        "{since_ko}부터 대시보드에서 웹훅 전송이 모두 실패로 표시됩니다. 최근 홈페이지 도메인을 정리했지만 웹훅 주소는 그대로 "
        "두었습니다. 엔드포인트 주소는 브라우저에서 정상적으로 열립니다. 원인을 확인해 주세요.")),
    "unknown_key_ip_restriction": ("en", (
        "API requests rejected with 403 from part of our infrastructure",
        "Since {since_en}, requests from part of our infrastructure get 403 from the Ledgerline API. The key is active and has "
        "all the scopes we need. Other machines using the same key work.")),
    "unknown_connected_account_header": ("ko", (
        "API 요청이 403으로 거부됩니다",
        "{since_ko}부터 일부 결제 조회와 환불 요청이 403 권한 오류로 거부됩니다. 키는 활성 상태이고 필요한 권한도 모두 있습니다. "
        "거부되는 건은 저희 플랫폼에 입점한 판매자들의 결제입니다.")),
    "unknown_issuer_fx_fee": ("ko", (
        "고객이 이중 결제를 주장합니다",
        "{date_ko}에 고객이 저희 결제가 카드 명세서에 두 줄로 찍혔다고 연락했습니다. 대시보드에는 {amount_disp} 결제가 한 건만 "
        "있고, 고객은 해외에서 발급된 카드를 사용했다고 합니다. 두 번째 항목이 무엇인지 알려 주세요.")),
    "unknown_duplicate_customer_subs": ("en", (
        "Customer charged twice for a subscription",
        "A subscriber was charged {full_disp} twice on {date_en} for the same plan. They did not change plans. Our signup flow "
        "was updated recently.")),
    "unknown_payout_bank_holiday": ("ko", (
        "정산금이 아직 도착하지 않았습니다",
        "{date_ko}에 들어와야 할 정산금 {payout_disp}이 아직 계좌에 없습니다. 대시보드에서는 정산이 생성된 것으로 보입니다. "
        "언제 입금되는지 확인해 주세요.")),
    "unknown_payout_currency_mismatch": ("en", (
        "Payout never reached our bank",
        "A payout of {payout_disp} was created on {date_en}, but our bank never received it, and now the dashboard shows "
        "payouts as paused. We opened a new business account last month.")),
}

# Fictional company names built from these parts.
NAME_PREFIX_EN = [
    "Brightline", "Cedarwood", "Harborview", "Lumenfield", "Quarrystone", "Saffron", "Tidewater", "Copperleaf", "Redfern",
    "Silverpine", "Juniperhill", "Orchardway", "Pinecrest", "Riverstone", "Stonebridge", "Bluefin", "Kestrel", "Larkspur",
    "Marigold", "Northgate", "Oakhaven", "Seabright", "Thornbury", "Wavecrest", "Amberlight", "Birchmoor", "Cloudberry",
    "Driftwood", "Elmstead", "Fernvale",
]
NAME_SUFFIX_EN = ["Goods", "Outfitters", "Labs", "Supply", "Commerce", "Analytics", "Travel", "Health", "Foods",
                  "Learning", "Studios", "Logistics", "Software", "Home", "Fitness", "Media"]

NAME_PREFIX_KO = [("다온", "daon"), ("한빛", "hanbit"), ("누리", "nuri"), ("새봄", "saebom"), ("바른", "bareun"),
                  ("온새", "onsae"), ("가람", "garam"), ("솔빛", "solbit"), ("마루", "maru"), ("별하", "byeolha"),
                  ("도담", "dodam"), ("이음", "ieum"), ("채움", "chaeum"), ("보람", "boram"), ("하랑", "harang")]
NAME_SUFFIX_KO = [("마켓", "market"), ("커머스", "commerce"), ("스토어", "store"), ("랩스", "labs"), ("트래블", "travel"),
                  ("푸드", "food"), ("에듀", "edu"), ("리빙", "living"), ("헬스", "health"), ("소프트", "soft")]
