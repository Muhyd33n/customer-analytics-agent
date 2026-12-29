"use strict";

const conversation = document.querySelector("#conversation");
const examples = document.querySelector("#examples");
const form = document.querySelector("#ask");
const box = document.querySelector("#question");
const askButton = form.querySelector("button");
const problem = document.querySelector("#problem");
const restart = document.querySelector("#restart");
const accessForm = document.querySelector("#access");
const codeBox = document.querySelector("#code");
const accessButton = accessForm.querySelector("button");
const accessProblem = document.querySelector("#access-problem");

const OPEN_ROW_LIMIT = 6;
const pounds = new Intl.NumberFormat("en-GB", {
  style: "currency", currency: "GBP", maximumFractionDigits: 0,
});

const CANNOT_CONNECT = "The app could not be reached. Check that it is running, then try again.";

let previousResponseId = null;
let waiting = false;

// Everything is added as text, never as HTML, so an answer cannot inject code.
function element(tag, { className, text } = {}, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  node.append(...children);
  return node;
}

function formatDate(iso) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  });
}

function count(number, noun) {
  return `${number} ${noun}${number === 1 ? "" : "s"}`;
}

/* Access code: only used when the app is hosted for other people */

function showAccessForm() {
  accessForm.hidden = false;
  form.hidden = true;
  examples.hidden = true;
  codeBox.focus();
}

function showQuestions() {
  accessForm.hidden = true;
  accessProblem.textContent = "";
  codeBox.value = "";
  form.hidden = false;
  examples.hidden = conversation.childElementCount > 0;
}

async function signIn(code) {
  if (accessButton.getAttribute("aria-disabled") === "true") return;

  if (!code) {
    accessProblem.textContent = "Enter the access code first.";
    codeBox.focus();
    return;
  }

  accessButton.setAttribute("aria-disabled", "true");
  accessProblem.textContent = "";

  try {
    const response = await fetch("/api/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code }),
    });

    if (response.ok) {
      showQuestions();
      box.focus();
    } else {
      const body = await response.json().catch(() => null);
      showAccessForm();
      accessProblem.textContent = typeof body?.detail === "string"
        ? body.detail
        : "The code could not be checked. Try again.";
    }
  } catch {
    showAccessForm();
    accessProblem.textContent = CANNOT_CONNECT;
  } finally {
    accessButton.setAttribute("aria-disabled", "false");
  }
}

async function start() {
  // A link ending in #code=... signs the visitor in. Browsers do not send
  // the part after # to the server, so the code stays out of its logs.
  const code = new URLSearchParams(location.hash.slice(1)).get("code");

  if (code) {
    history.replaceState(null, "", location.pathname);
    await signIn(code);
    return;
  }

  try {
    const response = await fetch("/api/session");
    const { signed_in: signedIn } = await response.json();
    if (signedIn) showQuestions();
    else showAccessForm();
  } catch {
    showQuestions();
    problem.textContent = CANNOT_CONNECT;
  }
}

/* Asking */

async function requestAnswer(question) {
  let response;

  try {
    response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question, previous_response_id: previousResponseId,
      }),
    });
  } catch {
    throw new Error(CANNOT_CONNECT);
  }

  const body = await response.json().catch(() => null);

  // The code was changed, or the sign-in expired.
  if (response.status === 401) showAccessForm();

  if (!response.ok || !body) {
    throw new Error(
      typeof body?.detail === "string"
        ? body.detail
        : "The question could not be answered. Try asking again."
    );
  }

  return body;
}

async function ask(question) {
  if (waiting) return;

  if (!question) {
    problem.textContent = "Type a question first.";
    box.focus();
    return;
  }

  setWaiting(true);
  problem.textContent = "";
  examples.hidden = true;
  box.value = "";

  const status = element("p", { className: "waiting", text: "Checking the records…" });
  const exchange = element(
    "article", { className: "exchange" },
    element("h2", { text: question }), status,
  );
  conversation.append(exchange);
  exchange.scrollIntoView({ block: "start" });

  try {
    const { answer, response_id, evidence } = await requestAnswer(question);
    const amounts = collectAmounts(evidence);
    const rendered = renderAnswer(answer, amounts);

    status.replaceWith(
      rendered,
      renderRecords(evidence, rendered.querySelector(".checked") !== null),
    );
    previousResponseId = response_id;
    restart.hidden = false;
    // Again, now that the answer has made the page long enough to scroll.
    exchange.scrollIntoView({ block: "start" });
  } catch (error) {
    exchange.remove();
    examples.hidden = form.hidden || conversation.childElementCount > 0;
    box.value ||= question;
    problem.textContent = error.message;
  } finally {
    setWaiting(false);
    if (!form.hidden) box.focus({ preventScroll: true });
  }
}

function setWaiting(value) {
  waiting = value;
  // aria-disabled rather than disabled, so keyboard focus is not lost.
  askButton.setAttribute("aria-disabled", String(value));
  askButton.textContent = value ? "Asking…" : "Ask";
  restart.disabled = value;
}

/* The answer: the small part of Markdown that the model uses */

function renderAnswer(markdown, amounts) {
  const root = element("div", { className: "answer" });
  const lines = markdown.split("\n");
  let list = null;
  let paragraph = null;

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i].trim();
    const item = line.match(/^(?:([-*•])|(\d+)[.)])\s+(.*)$/);
    const heading = line.match(/^#{1,6}\s+(.*)$/);

    if (line.startsWith("|") && /^\|[\s:|-]+$/.test(lines[i + 1]?.trim() ?? "")) {
      const rows = [cells(line)];
      i += 1;
      while (lines[i + 1]?.trim().startsWith("|")) {
        i += 1;
        rows.push(cells(lines[i].trim()));
      }
      root.append(markdownTable(rows, amounts));
      list = paragraph = null;
    } else if (item) {
      const tag = item[1] ? "ul" : "ol";
      if (list?.localName !== tag) {
        list = element(tag);
        if (tag === "ol") list.start = Number(item[2]);
        root.append(list);
      }
      list.append(element("li", {}, ...inline(item[3], amounts)));
      paragraph = null;
    } else if (heading) {
      root.append(element("h3", {}, ...inline(heading[1], amounts)));
      list = paragraph = null;
    } else if (!line) {
      // Keep the list open: models often leave blank lines between items.
      paragraph = null;
    } else if (paragraph) {
      paragraph.append(" ", ...inline(line, amounts));
    } else {
      paragraph = element("p", {}, ...inline(line, amounts));
      root.append(paragraph);
      list = null;
    }
  }

  return root;
}

function cells(line) {
  return line.replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim());
}

function markdownTable([header, ...rows], amounts) {
  const row = (tag, values) => element(
    "tr", {}, ...values.map((value) => element(tag, {}, ...inline(value, amounts))),
  );
  return element("div", { className: "scroll" }, element(
    "table", {},
    element("thead", {}, row("th", header)),
    element("tbody", {}, ...rows.map((values) => row("td", values))),
  ));
}

function inline(text, amounts) {
  return text.split(/(\*\*.+?\*\*|`[^`]+`)/).filter(Boolean).flatMap((part) => {
    if (/^\*\*.+\*\*$/.test(part)) {
      return [element("strong", {}, ...markAmounts(part.slice(2, -2), amounts))];
    }
    if (/^`.+`$/.test(part)) return [part.slice(1, -1)];
    return markAmounts(part, amounts);
  });
}

function markAmounts(text, amounts) {
  return text.split(/((?:£|GBP )\d[\d,]*(?:\.\d+)?)/).filter(Boolean).map((part) => {
    const isAmount = /^(?:£|GBP )\d/.test(part);
    const value = Number(part.replace(/[^\d.]/g, ""));
    return isAmount && amounts.has(value)
      ? element("span", { className: "checked", text: part })
      : part;
  });
}

function collectAmounts(evidence) {
  const amounts = new Set();
  for (const { result } of evidence) {
    if (result.revenue !== undefined) amounts.add(result.revenue);
    for (const customer of result.customers ?? []) amounts.add(customer.monetary);
  }
  return amounts;
}

/* The records behind the answer */

const CUSTOMER_COLUMNS = [
  ["Customer", (row) => row.customer_id],
  ["Segment", (row) => row.segment],
  ["Days since last purchase", (row) => row.recency ?? "Never", true],
  ["Purchases", (row) => row.frequency, true],
  ["Total spent", (row) => pounds.format(row.monetary), true],
];

const SEGMENT_COLUMNS = [
  ["Segment", (row) => row.segment],
  ["Revenue", (row) => pounds.format(row.revenue), true],
];

function renderRecords(evidence, hasCheckedAmounts) {
  const panel = element("div", { className: "records" });
  const segments = new Map();

  if (evidence.length === 0) {
    panel.append(element("p", {
      className: "note", text: "No customer records were used for this answer.",
    }));
  }

  for (const { result } of evidence) {
    if (result.error) {
      panel.append(element("p", { text: `Lookup failed: ${result.error}` }));
    } else if (result.customers) {
      panel.append(recordTable(customerTitle(result), CUSTOMER_COLUMNS, result.customers));
    } else {
      segments.set(result.segment, result);
    }
  }

  if (segments.size > 0) {
    panel.append(recordTable("Revenue by segment", SEGMENT_COLUMNS, [...segments.values()]));
  }

  if (hasCheckedAmounts) {
    panel.append(element("p", { className: "note" },
      "Amounts with a ",
      element("span", { className: "checked", text: "double underline" }),
      " in the answer also appear in these records.",
    ));
  }

  return panel;
}

function customerTitle(result) {
  const date = formatDate(result.as_of_date);
  const total = count(result.total_customers, "customer");
  const shown = result.truncated ? `, first ${result.customers.length} shown` : "";

  return result.inactive_days === undefined
    ? `Purchases by ${total} up to ${date}${shown}`
    : `${total} with no purchase for ${count(result.inactive_days, "day")} or more on ${date}${shown}`;
}

function recordTable(title, columns, rows) {
  const details = element("details", {}, element("summary", { text: title }));
  details.open = rows.length <= OPEN_ROW_LIMIT;

  if (rows.length === 0) {
    details.append(element("p", { text: "No matching records." }));
    return details;
  }

  const header = columns.map(([label, , numeric]) => {
    const cell = element("th", { className: numeric ? "number" : "", text: label });
    cell.scope = "col";
    return cell;
  });
  const body = rows.map((row) => element("tr", {}, ...columns.map(
    ([, value, numeric]) => element("td", {
      className: numeric ? "number" : "", text: value(row),
    }),
  )));

  details.append(element("div", { className: "scroll" }, element(
    "table", {},
    element("thead", {}, element("tr", {}, ...header)),
    element("tbody", {}, ...body),
  )));
  return details;
}

/* Events */

accessForm.addEventListener("submit", (event) => {
  event.preventDefault();
  signIn(codeBox.value.trim());
});

codeBox.addEventListener("input", () => { accessProblem.textContent = ""; });

form.addEventListener("submit", (event) => {
  event.preventDefault();
  ask(box.value.trim());
});

box.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});

box.addEventListener("input", () => { problem.textContent = ""; });

examples.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (button) ask(button.textContent);
});

restart.addEventListener("click", () => {
  previousResponseId = null;
  conversation.replaceChildren();
  examples.hidden = false;
  restart.hidden = true;
  problem.textContent = "";
  box.focus();
});

async function showDataset() {
  const response = await fetch("/api/dataset");
  if (!response.ok) return;
  const data = await response.json();
  document.querySelector("#dataset").textContent =
    `This demo holds made-up data: ${count(data.customers, "customer")} and `
    + `${count(data.transactions, "transaction")}, from ${formatDate(data.first_date)} `
    + `to ${formatDate(data.last_date)}.`;
}

showDataset().catch(() => {});
start();
