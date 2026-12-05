**OmniVLA — A Localized Multi-Agent Framework for Universal UI Automation through Visual Demonstration and Skill-Based Retrieval** 

**_Final Year Project Proposal_ Session 2026-2027** 

**A project submitted in partial fulfillment of the requirements for the Degree of BSc. (Hons.) BS in Software Engineering** 

### **Department of Computer Science** 

COMSATS University Islamabad (CUI), Lahore Campus 

# **Project Registration** 

|Project|ID (for offi|ce use)|||||
|---|---|---|---|---|---|---|
|Type o|f project||[✓] Tradi|tional        [  ] Industrial|[  ] Continuing||
|Nature|of project||[  ] Devel|opment        [✓] Research|& Development||
|Sustain<br>Goals (|able De<br>SDGs)|velopment|[  ] Good<br>[✓] Indus<br>[ ]Decen|Health and Well-Being<br>try, Innovation, and Infra<br>t Work and Economic Gr|[  ] Qual<br>structure     [  ] G<br>owth[ ]Climat|ity Education<br>ender Equality<br>e Action|
|Area o|f specializat|ion|[✓] Artif<br>Cybersec<br>[  ] Dat<br>[  ] Intern<br>(NLP)<br>[ ]Mobil|icial Intelligence (AI)<br>urity<br>a Science and Analytics<br>et of Things (IoT)         [<br>e AppDevelopment[ ]|[  ] Blockchai<br>[  ] Game<br>] Natural Langua<br>Web Developme|n          [  ]<br>Development<br>ge Processing<br>nt|
|Project<br>|GroupMe<br>|mbers<br>|||||
|Sr.#|Reg. #|Student<br>Name|Student<br>Name|Email ID|Phone #|Signature|
|(i)|FA23-<br>BSE-09<br>1<br>(Group<br>Leader)|Muhamm<br>Abdullah|ad<br>Khan|fa23-<br>bse-091@cuilahore.ed<br>u.pk|03265313186||
|(ii)|FA23-<br>BSE-12<br>9|Muhamm<br>Naveed S|ad<br>ajjad|fa23-<br>bse-129@cuilahore.ed<br>u.pk|03184532096||
|(iii)<br>Declar<br>require|FA23-<br>BSE-12<br>1<br>ation: FYP g<br>ments.|Muhamm<br>Huzaifa A<br>roup memb|ad<br>khtar<br>ers have cl|fa23-<br>bse-121@cuilahore.ed<br>u.pk<br>eared all prerequisite cours|03394013083<br>es for FYP-I as p|er their degree|
|For<br>(CSC2<br>Databa|41 Object<br>se Systems,|BS<br>Oriented P<br>HUM102|rogrammin<br>Report Wri|(Software<br>g, CSC291 Software En<br>tingSkills)|gineering Conc|Engineering)<br>epts, CSC270|



# **Plagiarism Free Certificate** 

This is to certify that, I am Muhammad Abdullah Khan S/o Qamar Zaib, group leader of FYP under registration no CUI/FA23-BSE-091/LHR at the Computer Science Department, COMSATS University Islamabad, Lahore. I declare that my FYP proposal is checked by my supervisor and the similarity index is 7% that is less than 20%, an acceptable limit by HEC. The report is attached herewith as Appendix A. 



Date: 08/03/2026   Name of Group Leader: Muhammad Abdullah Khan    Signature: 

Name of Supervisor: Dr Muhammad Hasanain Chaudary                  Co-Supervisor: Mr. Akhzar Nazir Designation: Assistant Professor Designation: Assistant Professor Signature: __________________ Signature: __________________ 

# **ABSTRACT** 

Robotic Process Automation (RPA) is a popular method in industry to automate repetitive desktop processes, with systems like "UiPath" and "Automation Anywhere" having been used by organizations to save time by simulating human actions but when a Web site or app alters its design, then these automations fail or may need to be rewritten. Recent advances In AI have seen cloud-based Vision Language Action (VLA) models that can communicate with software by visually comprehending screen but it requires sending sensitive information to external servers which is a serious privacy risk and API costs do not make them suitable for frequent tasks. We offer OmniVLA as a solution to this, being a fully local, privacy-preserving, and multi-agent desktop automation system that does not need to send any information to any external server. OmniVLA acquires tasks by human demonstrations, caches them as reusable Skills in a local ChromaDB vector database in the form of JSON and retrieves them with natural language via Retrieval-Augmented Generation (RAG). It is executed through a four agent LangGraph pipeline including a Planner, Vision Expert, Executor and Critic and three tiers of self-healing and a Human-in-the-Loop (HITL) protocol using Telegram to retrieve and recover errors. OmniVLA is designed to run on consumer grade hardware using 4-bit quantized Small Multimodal Models (SMMs) and only 6 GB VRAM, which should enable it to complete at least 60 percent of tasks, 80 percent of actions, and 85 percent of skill retrieval tasks, or provide secure and practical automation that can be used in enterprises. 

# **1. Introduction** 

Desktop automation tools have got better over time. They began as a basic program that merely repeated clicks on a mouse and keyboard keys, and today they are complete RPA platforms of large organizations. Applications such as UiPath, Automation Anywhere, and Blue Prism are used to automate the dull and repetitive computer tasks through adherence to scripts [1]. These scripts identify the buttons and text fields based on set of rules such as their location on the screen or name in the user interface and execute actions sequentially. The thing is that such an approach is extremely vulnerable. Even with the slightest alteration on the software interface, such as a button changes, renamed or the layout is altered, then the automation will cease. Once that occurs, a human being is required to in and fix the script manually [2]. It is even larger in cases of legacy software. Many valuable business information are still stored on legacy systems, including Java programs, SAP screens, mainframes terminals, and old-fashioned web portals, none of which are compatible with modern APIs or accessibility [3]. 

The most current advancement in AI automation is Vision Language Model. They do not rely on Document Object Model (DOM) such that they read through the screen and natural language instructions, which allows them to find the elements of the UI such as buttons, fields. These models too are likely to change layout [4]. The studies of SeeAct [5], CogAgent [6] and WebVoyager [7] demonstrate that using these models enables automation agents to traverse complex problems such as a human without using the DOM. According to NVIDIA research Voyager, such agents are also capable of learning as reusable skills [8]. These agents are able to be stored, retrieved and merged to deal with other emerging tasks. 

Three issues are behind the motivation of OmniVLA. Initially VLA offered on clouds such as Claude Computer Use [9], GPT-4V, will involve sending of screenshots and consumer information to third-party servers, which confirms a business risk to privacy and safety of confidential organizations like banks and healthcare. Second, the API calls are expensive, which makes it challenging to automate the API calls often on a desktop. The third issue is that none of the existing systems utilizes a mix of local execution, visual comprehension and reuseable abilities. The majority of the tools in cloud risking privacy or work locally and are based on scripts that are easily broken. 

OmniVLA is a local and private multi-agent architecture which addresses all the three issues. It does not use scripts, but a Demonstration and Retrieval approach. A teacher tool is an interface that allows users to accomplish a task which is documented and transformed into structured form of skills that can be read and reused in future by the agent. Such skills are saved in ChromaDB and can be accessed via prompts by thought RAG based search. The system is able to support desktop applications, web applications using Playwright and cross platform operations. OmniVLA does not provide mobile applications. System has human in the loop (HITL) protocol that will provide human supervision in unpredictable cases. 

The expected outcomes of OmniVLA include a functional desktop automation tool that can learn, save and replay tasks across different applications. It aims to complete at least 60% of tasks successfully, retrieve the right skills 85% of the time and perform actions less than 15 seconds or less. Its main goal is to combine local AI visual understanding, a reuseable skills library with RAG based search and the ability to share skills between users and Human in the loop (HITL) supervision 

# **2. Problem Statement** 

Current desktop automation faces major problems. Traditional RPA tools rely on coordinatebased scripts Document Object Model (DOM), which break whenever the interface changes making them unreliable for legacy systems yet these systems hold important enterprise data. Vision Langauge Actions models can understand UI screenshots, but they are run through cloud Apis like Claude Computer Use and GPT-4V creating privacy risks and high costs. Exisiting tools also cannot let users teach a workflow once and store it as a resuable skill. OmniVLA solces this by running locally on consumer hardware. It combines visual reasoning, a skill library with RAG based search and Human in the Loop protocol, where humans can oversee uncertain situations. This ensures the automation is secure, flexible, reuseable and across applications. 

# **3. Project Objectives** 

1. To create a Teacher Recording Tool which records user demonstrations and translates them into parameterized JSON Composite Skills with Visual Anchors and dynamic parameters. 

2. To implement a Skill Library using ChromaDB, allowing skills to be stored, retrieved by RAG-based search, shared and reused. 

3. To try and select the optimal Small Multimodal Model (SMM) i.e. Qwe2.5-VL-7B and Moondream3 in NVIDIA RTX 4050 according to speed, memory and accuracy with 4 bit quantization.. 

4. To create a multi-agent orchestration pipeline with LangGraph, which consists of four specialized agent personas (Planner, Vision Expert, Executor, Critic) that access skills in the library, have visual ground elements, run Atomic Skills, and check the results. 

5. To create a three level self healing process (Retry, Re-locate with Visual Anchor, and HITL escalation) with the help of Human-in-the-Loop (HITL) protocol through Telegram and allow errors to be corrected by humans and allow the system to be improved. 

6.To perform at or exceed the following measurable performance targets: 60 or higher task completion, 80 or higher action accuracy, 85 or higher skill retrieval accuracy, 75 or higher visual grounding IoU, and 15-second average action latency on 10 or more different cross-domain workflows. 

7.To create a local web dashboard (FastAPI) and Telegram Bot interface to remotely trigger tasks, monitor workflows, engage with HITL, and manage the library of skills, and use authentication and security controls. 

# **4. Related Work** 

The intelligent automation of UI is a relatively new concept that has emerged through the combination of computer vision, LLMs, and the agents. Such technologies enable the computers to comprehend screens and relate to them more intelligently. In this section, the most significant past work in four wide-ranging categories, which are traditional RPA tools, cloudbased Vision-Language-Action agents, research-based Vision-Language Model-based UI agents, and skill-oriented agent architectures, are addressed. 

## **Traditional RPA Platforms** 

Desktop automation is widely utilized in the industry by traditional platforms of RPA, including tools like UiPath [1], Automation Anywhere [2], and Blue Prism. These tools automate repetitive tasks by using Document Object Model selectors, accessibility API scripting, and coordinate scripting. These techniques are practical in structured environments. However, these techniques are not applicable in situations with changing user interfaces [2]. 

## **Cloud-Based VLA Agents** 

There are more sophisticated vision-based automation systems, like Claude Computer Use [9] and GPT-4V created by OpenAi. These agents are fed with screenshots and perform actions on the basis of these screenshots. Such tools are more acceptable than RPA tools. These tools are however cloud based, i.e. such screenshots are stored on external servers posing security threats. Second, API calls are expensive, so it is more difficult to establish automation tasks. 

## **Academic VLM-Based UI Agents** 

SelectAct [5] demonstrated that GPT-4V could be applied in automating tasks on the web by relating natural language to HTML elements founded on visual recognition. CogAgent [6] is a GUI-trained Vision Language Model which is capable of making exceptional results, and is also only able to run on exceptionally powerful GPUs with over 24GB of VRAM. WebVoyager [7] expanded on this idea, to allow multi-step operations across many web pages, so more complicated workflows are possible. These are web based, need expensive calculations on every action using VLMs without taking advantage of learnt skills, and need large cloud infrastructure, all of which is impractical. Skill-based Agent Architectures. 

## **Skill-Based Agent Architectures** 

One of the earliest to launch a skill library of agents in Minecraft was NVIDIA Voyager [8]. They are able to acquire new skills in every task, archive them in a library that can be accessed, and apply them to complex purposes. They can also utilize skills they had previously acquired, as compared to having to reinvent it whenever they need it. 

# **5. Proposed Methodology and Architecture** 

## **5.1 System Overview** 

The Teaching, Retrieval, and Execution stages constitute the four stages of the pipeline of the OmniVLA system. OmniVLA system consists of five significant components that are the Teacher Recording Tool, Skill Library (ChromaDB), Multi-Agent Pipeline (LangGraph), Interface Layer (Telegram, Web Dashboard) and Vision/Inference Engine (Quantized SMM ). All these parts of the OmniVLA system relate to one another in order to support the local, reusable, and human-driven desktop automation. 

## **5.2 Skill Architecture: Atomic and Composite Skills** 

OmniVLA’s skill set is divided into two levels: Atomic Skills and Composite Skills. Atomic Skills are the lightweight, GPU-free building blocks for execution in Python. This includes fundamental operations such as click at coordinates (x, y), typing text, key presses, scrolling in a certain direction by a specified amount, waiting for a number of seconds, and waiting for an element to appear with a specified anchor and timeout. Moving on is the user-taught workflow. This is characterized as a data structure, i.e., a JSON object with a semantic description used as input for a ChromaDB embedding. This includes parameters and their associated data types, e.g., $SEMESTER_NAME: text, followed by a series of atomic skill steps and their associated visual anchor images. 

## **5.3 Teaching Phase** 

User demonstrations are recorded to the Teacher Recording Tool (PyQt5/Tkinter GUI): 

- The user clicks on Start Recording and does something as a matter of course. 

- At every step mouse, keyboard, and screenshots are taken. 

- Automatic Extraction Visual Anchors around clicked UI elements. 

- The Parameter Tagging UX gives the opportunity to a user to mark typed values variable. 

- The system transforms the workflow into a Composite Skill JSON file. 

## **5.4 Skill Storage (RAG Pipeline)** 

The user-taught Composite Skills are stored in a local ChromaDB database. Each skill includes the JSON workflow, Visual Anchors (screenshots of UI elements), and metadata like parameters and usage history. The system uses semantic search with RAG to find skills accurately. Skills can also be exported or imported to share with other users. 

## **5.5 Multi-Agent Execution Pipeline** 

When a user gives a command, LangGraph runs four agents: 

- Planner: Finds the right Composite Skill and fills in variables from the user’s prompt. 

- Vision Expert: Looks at the current screen and the Visual Anchor to find the right UI element using the quantized VLM. 

- Executor: Performs actions like click, type, or scroll using Python libraries (PyAutoGUI/Playwright). 

- Critic: Checks if the action worked and decides whether to continue, retry, or ask the user for help. 

## **5.6 Self-Healing Mechanism** 

OmniVLA can fix problems automatically in three steps: 

1. Retry: Repeat the action a couple of times with small adjustments. 

2. Re-locate: Use the VLM to find the element again if it moved. 

3. HITL (Human-in-the-Loop): Pause and ask the user via Telegram to guide the system, and save the correction for future runs. 

## **5.7 VRAM Management Strategy** 

To run on normal GPUs (6 GB VRAM), OmniVLA: 

- Uses 4-bit quantized VLM to reduce memory use 

- Limits the context window to ~2048 tokens 

- Clears GPU cache between agents 

- Downscales screenshots to 720p 

- Monitors VRAM usage and warns at 90% capacity 

Since Atomic Skills run in Python, the heavy VLM is only used when needed, keeping the system lightweight and fast. 

# **6. Success Criterion** 

The following measurable criteria which are directly related to the objectives set in Section 3 will be used to determine whether the project was successful or not: 

**Functional Teacher Tool** : The tool has the ability to record user howtoes and generate valid parameterized JSON Composite Skills using Visual Anchors of at least 10 workflows in a variety of applications. 

**Working Skill Library:** The ChromaDB-based registry is capable of storing, embedding and recalling skills with 85% accuracy or above when searched by using natural language prompts. 

**Model Deployment:** At least one quantized VLM can be trained on the 6 GB VRAM budget of the RTX 4050 and can meet or exceed 0.75 Model Deployment: At least one quantized VLM can be trained on the 6GB VRAM budget of the RTX 4050 and achieve 0.75 or more on UI element grounding on 50 or more test screenshots. 

**End-to-End Pipeline:** The entire multi-agent pipeline (Teach → Store → Retrieve → Execute) is able to end to end automate at least 6 out of 10 varied test workflows without any human interaction (≥60% Task Completion Rate). 

**Self-Healing Effectiveness:** The mechanism of the three tiers of self-healing of at least 50 percent of known failures without the need to enter the state of HITL. 

**Skill Portability:** More than half of the exported skills are successfully implemented when imported to another machine with similar applications. 

**Latency Constraint:** The average action latency (including VLM inference) is not more than 15 seconds per action. 

**HITL Functionality:** The Telegram Bot and HITL protocol effectively pause execution, inform the user, get instructions and continue execution in both in-test and out-test conditions. 

The success criteria are realistic but high-end. The key success indicators will consist of quantitative assessment tables, end-to-end teaching and execution of skills demonstrations, and relative performance as compared to a PyAutoGui baseline. 

# **7. Team Roles and Responsibilities** 

|**Team Member**||**Activity**|**Tentative Date**|
|---|---|---|---|
|Muhammad Abdullah<br>(AI/Vision Engineer)|Khan|VLM benchmarking: test<br>Qwen2.5-VL-7B,<br>Moondream3,<br>Phi-4-<br>multimodal on RTX 4050|Month 1–2|
|||Primary model selection based<br>on VRAM, latency, grounding<br>accuracy|Month 2|
|||Implement Vision module:<br>model<br>loading,<br>4-bit<br>quantization, inferencepipeline|Month 2–3|
|||Implement Visual Anchor<br>matching (template matching +<br>embeddingsimilarity)|Month 3–4|
|||Build evaluation harness: 50+<br>labeled screenshots, IoU<br>benchmarking|Month 3–4|
|||Craft and refine system prompts<br>for all four agentpersonas|Month 4–5|
|||Implement confidence scoring<br>and screenshot comparison for<br>Critic agent(SSIM)|Month 5–6|
|||Fine-tune VLM with QLoRA if<br>grounding accuracy below<br>target|Month 6–7|
|||Generate Visual Anchor<br>embeddings (CLIP/SigLIP),<br>optimize inference speed|Month 7–10|
|||Evaluation, report writing, and<br>defensepreparation|Month 10–12|
|Naveed<br>(Orchestration & State<br>Engineer)|Sajjad<br>Mgmt|Study LangGraph: build toy<br>multi-agent pipeline|Month 1–2|
|||Design Skill JSON schema<br>(Atomic + Composite) and<br>OmniVLAState schema|Month 2|
|||Implement Skill Registry with<br>ChromaDB: register, retrieve,<br>export, import|Month 3–4|
|||Implement Atomic Skill<br>definitions<br>(click,<br>type,|Month 3–4|



||press_key, scroll, wait)||
|---|---|---|
||Implement LangGraph state<br>machine with Planner Node and<br>conditional routing|Month 4–5|
||Implement all agent nodes<br>(Vision, Executor, Critic) as<br>LangGraph nodes|Month 5|
||Implement three-tier self-<br>healing mechanism and multi-<br>skill chaining|Month 5–7|
||Enhance ChromaDB: success<br>tracking, HITL correction<br>storage, skill versioning|Month 7–8|
||Implement<br>LangGraph<br>interrupt_before for HITL<br>pause/resume|Month 8–9|
||Stress test state management,<br>evaluation, report writing|Month 9–12|
|Huzaifa<br>Akhtar<br>(System/Full-Stack Engineer)|Build screen recording module<br>(pynput + mss/PIL)|Month 2–3|
||Build Teacher Tool desktop<br>GUI (PyQt5/Tkinter) with<br>Start/Stop/Save|Month 2–3|
||Implement Visual Anchor<br>extraction and Parameter<br>TaggingUX|Month 3–4|
||Implement Skill serialization to<br>structured JSON format|Month 3–4|
||Implement Executor module<br>with DPI-awareness (Windows<br>ctypes)|Month 4–5|
||Build screenshot capture<br>utilities<br>and<br>Playwright<br>integration for web workflows|Month 4–6|
||Implement Telegram Bot with<br>skill execution triggers and<br>HITL flow|Month 7–8|
||Implement security layer<br>(whitelist, PIN) and local web<br>dashboard(FastAPI)|Month 8–9|
||Polish Teacher Tool UI, cross-<br>resolution testing, packaging<br>(PyInstaller)|Month 9–10|
||Demo video creation, report<br>writing, defensepreparation|Month 10–12|



Shared Tasks (All Members): GitHub repository setup, Python environment configuration, CUDA verification, cross-domain workflow testing, FYP report writing, and presentation preparation. 



<!-- Start of picture text -->
a<br>‘Model Selection =a [| ||<br>Vis ionual Module Anchor Matching Implementation | | || _<br>[Eta aes anna | | | a<br>[suman tigen | ee<br>[coi sors Oicrossay ||| | pp<br>[witFresnrevinaen [P| |<br>[vast Anerenbsrttmeton [P| | =<br>er<br>a<br>———aee oe ee<br>[asi Sire || re<br>[testo Sawin Pansies [||| a<br>ec<br>edGaltoelng &tAal-SlChehing |] as | tl |<br>[imPsasineaneisaen | |p pp<br>ee<br>[eranaasd | —] eees<br>mame | a<br>[saectsirw.co0 [| ee<br>[courier | Pe<br>‘Screenshot<br>“Telegram Bot Utls & Playwright Integration |<br>os& HITL Flow roi ot |i i<br>[rah coeeneteis ewe [| P|} [|| [|<br>[bon wis bevexPrevatn | | —- |[|||]<br>[onvsavsememncns | || || 1-11 |_|<br>[seseoonvontrteang | [| || [nm et J<br>[nenestarenninrwe || ||) | |<br>Legend: ill Abdulah (AUVision) [ll Naveed (Orchestration) fl] Huzaia (FullStack) ll All Members (Shared)<br><!-- End of picture text -->

# **8. Tools and Technologies** 

The following table lists the tools and technologies planned for use in the OmniVLA project: 

|**Component**|**Technology**|**Purpose**|
|---|---|---|
|Core VLM|Qwen2.5-VL-7B<br>or<br>Moondream3(4-bit)|Visual grounding, anchor<br>resolution, visual reasoning|
|Fallback VLM|Moondream2 (1.6B)|Quick verification, simple<br>checks, lightweight fallback|
|UI Detection|YOLOv8-nano / OmniParser<br>(optional)|Complementary bounding box<br>detection for UI elements|
|Agent Orchestration|LangGraph (LangChain)|Stateful multi-agent workflow<br>graph with conditional routing|
|Skill Storage (RAG)|ChromaDB|Vector database for skill<br>embedding, semantic retrieval|
|Skill Format|JSON + JSON Schema|Parameterized Composite Skill<br>definitions|
|Desktop Automation|PyAutoGUI + pynput|Mouse/keyboard control, screen<br>capture, event recording|
|Web Automation|Playwright (Python)|Browser-based<br>workflow<br>execution|
|Remote Interface|python-telegram-bot|HITL notifications, remote skill<br>execution triggers|
|Local Dashboard|FastAPI + HTML/CSS/JS|Monitoring, control, Skill<br>Librarymanagement UI|
|Image Processing|OpenCV + Pillow|Screenshot<br>manipulation,<br>template matching, SSIM|
|Embeddings|OpenCLIP (SigLIP)|Visual anchor and skill<br>description embeddings|
|Quantization|bitsandbytes / llama.cpp|4-bit NF4 quantization for<br>VRAM-efficient inference|
|Deep Learning|PyTorch 2.x + HuggingFace<br>Transformers|Model loading, inference, fine-<br>tuning (QLoRA via PEFT)|
|DesktopGUI|PyQt5 / PySide6|Teacher RecordingTool GUI|
|Language|Python 3.10+|Core development language|
|Version Control|Git + GitHub|Source control, branching, code<br>review|
|GPU|NVIDIA RTX 4050 (6 GB<br>VRAM)|Local AI inference|
|OperatingSystem|Windows 10/11|Primarytargetplatform|



# **References** 

- [1]  UiPath, "UiPath Robotic Process Automation Platform," 2024. [Online]. Available: https://www.uipath.com/. [Accessed 1 3 2026]. 

- [2]  A. Leshob, A. Bourdeauand and P. Mireille, "Robotic Process Automation: Overview and Opportunities," in Proc. Int. Conf. Business Process Management, 2022. 

- [3]  M. Tornbohm and R. Dunie, "Market Guide for Robotic Process Automation," Gartner Research, 2020. 

- [4]  S. Yang, T. Zhang, Z. Yu, and Y. Cao, "SeeClick: Harnessing GUI Grounding for Advanced Visual GUI Agents," in Proc. 62nd Annu. Meeting Assoc. Comput. Linguistics (ACL), 2024. 

- [5]  B. Zheng, B. Gou, J. Kil, H. Sun, and Y. Su, "GPT-4V(ision) is a Generalist Web Agent, if Grounded," in Proc. 41st Int. Conf. Machine Learning (ICML), 2024. 

- [6]  W. Hong et al., "CogAgent: A Visual Language Model for GUI Agents," in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR), 2024. 

- [7]  Y. He et al., "WebVoyager: Building an End-to-End Web Agent with Large Multimodal Models," in Proc. 62nd Annu. Meeting Assoc. Comput. Linguistics (ACL), 2024. 

- [8]  G. Wang et al., "Voyager: An Open-Ended Embodied Agent with Large Language Models," in Advances in Neural Information Processing Systems (NeurIPS), 2023. 

- [9]  Anthropic, "Introducing Computer Use, a New Claude 3.5 Sonnet, and a New Claude 3.5 Haiku," 2024. [Online]. Available: https://www.anthropic.com/news/3-5-models-and-computer-use. [Accessed 1 3 2026]. 

- [10] LangChain, "LangGraph: Build Stateful, Multi-Agent Applications," 2024. [Online]. Available: https://www.langchain.com/langgraph. [Accessed 1 3 2026]. 

- [11] T. Dettmers, A. Pagnoni, A. Holtzman, and L. Zettlemoyer, "QLoRA: Efficient Finetuning of Quantized Language Models," in Advances in Neural Information Processing Systems (NeurIPS), 2023. 

- [12] Chroma, "ChromaDB — the AI-native open-source embedding database," 2024. [Online]. Available: https://www.trychroma.com/. [Accessed 1 3 2026]. 



<!-- Start of picture text -->
3726,2:12 PM Tumitin- OriginalityReport - OmiVLA<br>Turnitin Originality Report<br>Processedon: 07-Mar-20262:07 PH PCT<br>10: 2096786009<br>ore Court: 3373 ‘Similanty by Source<br>Sumit: 1 Similarity Index Ineret Sources: 5%<br>- Aabestors: 58<br>OmniVLA By Naveed Sajjad 7% ‘Student Papers: 7%<br>2% match (student papers from 14-Dec-2025)<br>Submitted to COMSATS University Islamabad, Lahore Campus on 2025-12-14<br>1% match (Internet from 30-Jul-2025)<br>bttps://ansiv-ora/pdf/2503.07919<br>1% match (Internet from 25-Dec-2025)<br>1% match (Internet from 03-Oct-2025)<br>1% match (student papers from 29-Dec-2025)<br>Submitted to Aalto Vionisto on 2025-12-20<br>1% match (student papers from 02-Mar-2026)<br>‘Submitted to Coventry University on 2026-03-02<br>1% match (Internet from 25-Feb-2026)<br>< 1% match (student papers from 12-Sep-2025)<br>‘Submitted to University of Liverpool on 2025-00-12<br>< 1% match (student papers from 28-Feb-2026)<br>‘Submitted to National Insitute of Business Management Sri Lanka on 2026-02-28.<br>< 1% match (Internet from 31-Jan-2025)<br>‘its://uowjjfmr.com/naners/2024/6/30854dt<br><!-- End of picture text -->

**Appendix A** 

**Appendix B** 



<!-- Start of picture text -->
Naveed Sajjad<br>OmniVLA<br>B auick submis<br>$2 Quick submit<br>Document Details<br>seas characters<br>nor? 236 201 Pu crs<br>mice<br>Pl turnitin — rse <4. cone rage tetedentD mele aceezison<br>PI] turnitin rage s4-s1weaing oversew Sdemission 1D wrosid1 500715849<br>0% detected as AI Races<br>Detection Groups<br><!-- End of picture text -->

