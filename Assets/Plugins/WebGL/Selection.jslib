mergeInto(LibraryManager.library,{
    AbyssResume:function(){
        var frame=document.getElementById('abyss-selection');
        if(frame){frame.style.display='block';frame.focus();}
    },
    AbyssSelect:function(url,name){
        var frame=document.createElement('iframe'),current=UTF8ToString(name);
        frame.id='abyss-selection';
        frame.title='Abyss Wanderer';
        frame.style.cssText='position:fixed;inset:0;border:0;width:100%;height:100%;z-index:2147483647;background:#080a10';
        frame.src=UTF8ToString(url);
        function receive(e){
            if(e.source!==frame.contentWindow||e.origin!==location.origin||!e.data)return;
            if(e.data.type==='abyss-ready'){
                frame.contentWindow.postMessage({type:'abyss-init',name:current},location.origin);
            }
            if(e.data.type==='abyss-preview'){
                frame.style.display='none';
                if(Module['canvas'])Module['canvas'].focus();
                SendMessage('Abyss','PreviewSelection',e.data.silver?'1':'0');
            }
            if(e.data.type==='abyss-select'){
                window.removeEventListener('message',receive);
                frame.remove();
                if(Module['canvas'])Module['canvas'].focus();
                SendMessage('Abyss','ConfirmSelection',JSON.stringify(e.data));
            }
        }
        window.addEventListener('message',receive);
        document.body.appendChild(frame);
    }
});
