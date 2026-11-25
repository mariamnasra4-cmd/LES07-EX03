## \## 1. What did we ask the agent?

## 

## We asked Codex to build and connect an MCP server for Gmail and Google Calendar. We used it to create a Gmail draft and a calendar event. Then we asked it to find a free hour and schedule a “Study group” event after we confirmed the time.

## 

## \## 2. How did we check that the result is correct?

## 

## We ran `/mcp` and saw that the server was connected with six tools. We checked the draft in Gmail and the test event in Google Calendar. The availability check failed at first because it needed an additional permission. After granting that permission separately, the tool found a free slot from 09:00 to 10:00, and Codex reported that it created the “Study group” event in that slot.

## 

## \## 3. Which tool did we leave out, and why?

## 

## We left out tools for sending emails and deleting events so those actions would stay under the user's control. We simulated both requests and confirmed that our MCP server did not expose a tool for either action.

## 

## \## 4. Direct Python script vs. MCP: what changed?

## 

## In the previous exercise, we ran a Python script that performed a fixed set of actions. With MCP, we could ask for a different task in plain English, and Codex selected the tools it needed from the same server. For example, it checked availability first and created the event after we confirmed the suggested time.

