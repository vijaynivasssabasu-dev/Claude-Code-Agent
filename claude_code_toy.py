import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from langchain.agents.middleware import FilesystemFileSearchMiddleware
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage, SystemMessage, ToolMessage
from langchain.tools import tool
from langchain_community.agent_toolkits import FileManagementToolkit
from langchain_community.tools import ShellTool
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel



CURRENT_DIR = Path.cwd().resolve()
BASE_DIR = next(
    (path for path in (CURRENT_DIR, *CURRENT_DIR.parents)
     if (path / "Claude Code Agent.ipynb").exists()),
    CURRENT_DIR,
)
load_dotenv(BASE_DIR / ".env")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("Set GOOGLE_API_KEY in the .env file.")

WORKDIR = (BASE_DIR / "my_project").resolve()
WORKDIR.mkdir(parents=True, exist_ok=True)
os.chdir(WORKDIR)

CLAUDE_MD = WORKDIR / "CLAUDE.md"
MEMORY_MD = WORKDIR / "MEMORY.md"

model = init_chat_model(
    "google_genai:gemini-3.5-flash-lite",
    api_key=GOOGLE_API_KEY,
)


toolkit = FileManagementToolkit(
    root_dir=str(WORKDIR),
    selected_tools=["read_file", "write_file"],
)
read_file, write_file = toolkit.get_tools()

search = FilesystemFileSearchMiddleware(root_path=str(WORKDIR))
glob_search, grep_search = search.tools


@tool
def edit_file(file_path: str, old_text: str, new_text: str) -> str:
    """Replace old_text when it appears exactly once in a workspace file."""
    path = (WORKDIR / file_path).resolve()
    if not path.is_relative_to(WORKDIR):
        return f"Error: {file_path} is outside the workspace."
    if not path.is_file():
        return f"Error: {file_path} does not exist."

    content = path.read_text(encoding="utf-8")
    count = content.count(old_text)
    if count != 1:
        return (
            f"Error: old_text found {count} times in {file_path}; "
            "it must appear exactly once."
        )

    path.write_text(content.replace(old_text, new_text), encoding="utf-8")
    return f"Updated {file_path}."


@tool
def save_memory(note: str) -> str:
    """Save a short note for future conversations."""
    with MEMORY_MD.open("a", encoding="utf-8") as memory_file:
        memory_file.write(f"- {note.strip()}\n")
    return "Saved 1 memory."


shell = ShellTool()
TOOLS = [
    read_file,
    write_file,
    glob_search,
    grep_search,
    edit_file,
    shell,
    save_memory,
]

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
if TAVILY_API_KEY:
    web_search = TavilySearch(
        max_results=5,
        tavily_api_key=TAVILY_API_KEY,
    )
    TOOLS.append(web_search)


NEEDS_PERMISSION = {
    write_file.name,
    edit_file.name,
    shell.name,
    save_memory.name,
}
if TAVILY_API_KEY:
    NEEDS_PERMISSION.add(web_search.name)

ALLOWED_THIS_SESSION = set()
tool_node = ToolNode(TOOLS, handle_tool_errors=True)
console = Console()
def permission_key(call):
    if call["name"] == shell.name:
        return (call["name"], str(call["args"].get("commands")))
    return (call["name"], None)


def needs_asking(call):
    return (
        call["name"] in NEEDS_PERMISSION
        and permission_key(call) not in ALLOWED_THIS_SESSION
    )


def system_prompt() -> SystemMessage:
    rules = (
        CLAUDE_MD.read_text(encoding="utf-8")
        if CLAUDE_MD.exists()
        else "No project rules yet."
    )
    notes = (
        MEMORY_MD.read_text(encoding="utf-8")
        if MEMORY_MD.exists()
        else "No saved memories yet."
    )
    web_rule = (
        "Web search is available."
        if TAVILY_API_KEY
        else "Web search is unavailable because TAVILY_API_KEY is not set."
    )
    return SystemMessage(
        content=f"""You are a coding agent working in {WORKDIR}.
Use the available file, search, terminal, and memory tools when useful.
Search result paths may start with "/"; remove that leading slash when
passing a path to another file tool.
{web_rule}

PROJECT RULES:
{rules}

SAVED MEMORIES:
{notes}"""
    )


def agent(state: MessagesState):
    response = model.bind_tools(TOOLS).invoke(
        [system_prompt(), *state["messages"]]
    )
    return {"messages": [response]}


def run_tools(state: MessagesState):
    return tool_node.invoke(state)


def route(state: MessagesState):
    calls = state["messages"][-1].tool_calls
    if not calls:
        return END
    if any(needs_asking(call) for call in calls):
        return "human_review"
    return "tools"


def human_review(state: MessagesState):
    calls = state["messages"][-1].tool_calls
    risky_calls = [call for call in calls if needs_asking(call)]
    answer = interrupt(
        [
            {"tool": call["name"], "args": call["args"]}
            for call in risky_calls
        ]
    )

    if answer == "no":
        return {
            "messages": [
                ToolMessage(
                    content="The user denied this action; it was not run.",
                    tool_call_id=call["id"],
                )
                for call in calls
            ]
        }

    if answer == "always":
        for call in risky_calls:
            ALLOWED_THIS_SESSION.add(permission_key(call))

    return {}


def after_review(state: MessagesState):
    if state["messages"][-1].type == "tool":
        return "agent"
    return "tools"


builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("human_review", human_review)
builder.add_node("tools", run_tools)
builder.add_edge(START, "agent")
builder.add_conditional_edges(
    "agent",
    route,
    ["human_review", "tools", END],
)
builder.add_conditional_edges(
    "human_review",
    after_review,
    ["tools", "agent"],
)
builder.add_edge("tools", "agent")
claude_code = builder.compile(checkpointer=InMemorySaver())


def show_messages(messages, already_shown):
    for message in messages[already_shown:]:
        if message.type == "ai":
            if message.text:
                console.print(
                    f"\n:white_circle: {escape(str(message.text))}"
                )
            for call in message.tool_calls:
                console.print(
                    f"\n[bold #7dd3fc]ACTION[/] [bold]{call['name']}[/] "
                    f"{escape(str(call['args']))}"
                )
        elif message.type == "tool":
            text = getattr(message, "text", "") or str(message.content)
            tool_name = getattr(message, "name", None) or "Tool"
            console.print(
                Panel(
                    escape(str(text)),
                    title=f"{tool_name} result",
                    style="white on #05070a",
                    border_style="#7dd3fc",
                )
            )
    return len(messages)




def ask_permission(calls):
    text = "\n".join(
        f"{call['tool']} {escape(str(call['args']))}"
        for call in calls
    )
    console.print(
        Panel(
            f"{text}\n\nAllow this action?\n"
            "1. Yes\n2. Yes, always\n3. No",
            title="Permission required",
            style="white on #05070a",
            border_style="#7dd3fc",
        )
    )

    choice = console.input("Choose 1, 2, or 3: ").strip()
    while choice not in {"1", "2", "3"}:
        choice = console.input("Please choose 1, 2, or 3: ").strip()
    return {"1": "yes", "2": "always", "3": "no"}[choice]


ACTION_COMMANDS = {
    "/explore": "Explore the workspace and summarize its structure",
    "/files": "Find and list relevant files",
    "/search": "Search the workspace for",
    "/read": "Read and explain the file",
    "/write": "Create or overwrite the workspace file",
    "/edit": "Edit the workspace file as follows",
    "/terminal": "Run this command in the workspace",
    "/web": "Search the web for",
    "/remember": "Remember this preference for future tasks",
}




def show_help():
    console.print(
        Panel(
            "Type a task normally, or use one of these shortcuts:\n"
            "/explore  /files  /search <text>  /read <path>\n"
            "/write <path and content>  /edit <instructions>\n"
            "/terminal <command>  /web <query>  /remember <note>\n"
            "/actions  /clear  /help  /exit",
            title="Commands",
            style="white on #05070a",
            border_style="#7dd3fc",
        )
    )




def clear_chat(config):
    console.clear()
    config["configurable"]["thread_id"] = uuid4().hex
    ALLOWED_THIS_SESSION.clear()
    console.print(
        Panel.fit(
            "Conversation cleared. Project files and saved memory are unchanged.",
            style="white on #05070a",
            border_style="#7dd3fc",
        )
    )




def chat():
    config = {"configurable": {"thread_id": uuid4().hex}}
    shown = 0

    console.print(
        Panel.fit(
            "Welcome to our Claude Code toy!\n"
            "Type /help for commands or /exit to quit.",
            style="white on #05070a",
            border_style="#7dd3fc",
        )
    )

    while True:
        task = console.input("\n[bold #7dd3fc]>[/] ").strip()
        if not task:
            console.print("Please enter a task.")
            continue
        if task == "/exit":
            break
        if task in {"/help", "/actions"}:
            show_help()
            continue
        if task == "/clear":
            clear_chat(config)
            shown = 0
            continue

        command, _, details = task.partition(" ")
        if command in ACTION_COMMANDS:
            task = ACTION_COMMANDS[command]
            if details:
                task = f"{task}: {details}"

        result = claude_code.invoke(
            {"messages": [HumanMessage(content=task)]},
            config,
        )
        shown = show_messages(result["messages"], shown)

        while "__interrupt__" in result:
            answer = ask_permission(result["__interrupt__"][0].value)
            result = claude_code.invoke(Command(resume=answer), config)
            shown = show_messages(result["messages"], shown)


if __name__ == "__main__":
    chat()
