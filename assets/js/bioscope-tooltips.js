/* Shared BioScope tooltip behaviour.
 * The visual balloon is defined in bioscope-shell.css. This helper makes
 * dynamically added tips keyboard-accessible and keeps a native fallback.
 */
(function(){
  function enhance(root){
    const nodes=[];
    if(root && root.nodeType===1 && root.matches("[data-tip]")) nodes.push(root);
    if(root && root.querySelectorAll) nodes.push(...root.querySelectorAll("[data-tip]"));
    for(const element of nodes){
      const tip=(element.getAttribute("data-tip")||"").trim();
      if(!tip) continue;
      if(!element.hasAttribute("title")) element.setAttribute("title",tip);
      if(!element.matches("a,button,input,select,textarea,summary,[tabindex],[contenteditable='true']")){
        element.setAttribute("tabindex","0");
      }
    }
  }
  enhance(document);
  const observer=new MutationObserver(records=>{
    for(const record of records){
      if(record.type==="attributes") enhance(record.target);
      for(const node of record.addedNodes) if(node.nodeType===1) enhance(node);
    }
  });
  observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,attributeFilter:["data-tip"]});
})();
