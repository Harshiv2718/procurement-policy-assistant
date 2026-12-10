const h = React.createElement;
const {useState, useEffect} = React;
const blank = {purpose:"",amount:"",quotes:"",finance:"",personal_data:"unknown",privacy:""};

function PolicyQuestion() {
  const [question,setQuestion]=useState("");
  const [answer,setAnswer]=useState(null);
  const [busy,setBusy]=useState(false);
  async function ask(event) {
    event.preventDefault(); setBusy(true); setAnswer(null);
    try {
      const response=await fetch("/api/questions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question})});
      const data=await response.json();
      setAnswer(response.ok ? data : {message:data.error});
    } catch { setAnswer({message:"Could not reach the local server."}); }
    finally { setBusy(false); }
  }
  return h("details",null,h("summary",null,"Ask the local language model"),
    h("form",{onSubmit:ask},h("label",null,"Question about the sample policy",h("input",{required:true,maxLength:600,disabled:busy,value:question,onChange:e=>{setQuestion(e.target.value);setAnswer(null);}})),
    h("button",{disabled:busy},busy?"Finding a clause…":"Find a clause")),
    h("small",null,"Requires Ollama running locally. The assistant suggests one clause for you to check."),
    answer&&h("p",{"aria-live":"polite"},answer.message,answer.citation&&h("small",null,answer.clause+" · "+answer.citation)));
}

function App() {
  const [catalog,setCatalog] = useState(null);
  const [form,setForm] = useState(blank);
  const [result,setResult] = useState(null);
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  useEffect(() => { fetch("/api/policy").then(r => r.json()).then(setCatalog).catch(() => setError("Could not load the sample policy. Reload to retry.")); }, []);
  function update(next) { setForm(next); setResult(null); setError(""); }
  function field(key,label,type="text") {
    const props = {value:form[key], disabled:busy, onChange:e=>update({...form,[key]:e.target.value})};
    return h("label",null,label,key==="personal_data" ? h("select",props,...["unknown","yes","no"].map(v=>h("option",{key:v},v))) :
      key==="purpose" ? h("textarea",{...props,rows:2,maxLength:1200}) : h("input",{...props,type,step:key==="amount"?"0.01":"1",min:key==="amount"?"0.01":"0"}));
  }
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError(""); setResult(null);
    try {
      const response = await fetch("/api/reviews",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({...form,quotes:form.quotes===""?null:Number(form.quotes)})});
      const body=await response.json();
      if (!response.ok) throw new Error(body.error);
      setResult(body);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return h(React.Fragment,null,h("header",null,h("h1",null,"Procurement Policy Assistant"),h("p",null,"Check a purchase request against a fictional Canadian-dollar purchasing policy.")),
    h("div",{className:"grid"},h("section",null,h("h2",null,"Purchase request"),
      h("label",null,"Load a sample",h("select",{value:"",disabled:busy,onChange:e=>{if(e.target.value)update({...catalog.examples[e.target.value]});}},
        h("option",{value:""},"Choose a request"),...Object.keys(catalog?.examples||{}).map(v=>h("option",{key:v},v)))),
      h("form",{onSubmit:submit},field("purpose","Business purpose"),field("amount","Amount (CAD)","number"),field("quotes","Supplier quote count","number"),
        field("personal_data","Personal data involved?"),field("finance","Finance review reference"),field("privacy","Privacy review reference"),
        h("button",{disabled:busy},busy?"Checking…":"Check request"))),
      h("section",{"aria-live":"polite"},h("h2",null,"Reviewer checklist"),error&&h("p",{className:"error",role:"alert"},error),
        result?h(React.Fragment,null,h("strong",null,result.status),h("p",null,result.open_items+" open item(s)"),
          ...result.findings.map(f=>h("article",{key:f.clause},h("strong",null,f.clause+" · "+f.status),h("p",null,f.message),h("small",null,f.citation))),
          h("p",null,result.decision_policy)):h("p",null,"Submit a request to see which clauses apply and what information the reviewer still needs."),
        h(PolicyQuestion),catalog&&h("details",null,h("summary",null,"Read the sample policy"),...Object.entries(catalog.policy).map(([id,v])=>h("p",{key:id},id+" · "+v))))),
    h("footer",null,"Portfolio demo · Synthetic examples · No purchasing authority"));
}
ReactDOM.createRoot(document.getElementById("root")).render(h(App));
