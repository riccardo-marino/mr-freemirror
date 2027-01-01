<?php
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;

function go_back(){
    wp_safe_redirect(admin_url('tools.php?page=mr-freemirror'));
    exit;
}
function plan($mode,$ids=[],$limit=5){
    if ($mode==='manual'){
        $ids=wp_list_pluck(articles($ids),'ID');
        $check=edition($ids);
        if(is_wp_error($check)) wp_die(esc_html($check->get_error_message()));
        update_option('mrfm_selection',$ids,false);
    }
    update_option('mrfm_plan',['mode'=>$mode,'ids'=>$ids,'limit'=>max(1,min(20,(int)$limit)),'rev'=>wp_generate_uuid4()],false);
}
function when($time){
    return $time ? wp_date('d/m/Y H:i',$time) : '—';
}
function labels(){
    return ['ok'=>ui('Edition verified','Edizione verificata'),'offline'=>ui('Node unavailable','Nodo non disponibile'),'failed'=>ui('Publishing or verification failed','Errore di pubblicazione o verifica'),'invalid'=>ui('Invalid content','Contenuto non valido'),'empty'=>ui('No eligible posts','Nessun articolo esportabile'),'waiting'=>ui('Waiting','In attesa')];
}
function panel(){
    $plan=get_option('mrfm_plan',['mode'=>'off']);
    $state=get_option('mrfm_state',[]);
    $seen=$state['seen']??0;
    $paired=(bool)get_option('mrfm_secret');
    $fresh=$paired && $seen>time()-720;
    $node=$fresh ? (!empty($state['up'])?ui('Reachable','Raggiungibile'):ui('Unreachable','Non raggiungibile')) : ui('Unknown','Da verificare');
    $mode=$plan['mode'];
    $labels=labels();
    $history=get_option('mrfm_history',[]);
    $status=$mode==='off'?ui('Paused','In pausa'):(($state['rev']??'')!==$plan['rev']?ui('Queued','In coda'):($labels[$state['status']??'waiting']??'—'));
    ?>
    <div style="background:white;padding:16px;border:1px solid #ccd0d4;margin-bottom:16px">
    <h2 style="margin-top:0"><?php echo esc_html(ui('Local sync','Sincronizzazione locale')); ?></h2>
    <p><strong><?php echo esc_html($status); ?></strong> · <?php echo esc_html($mode==='auto'?sprintf(ui('Latest %d posts','Ultimi %d articoli'),$plan['limit']):($mode==='manual'?ui('Manual selection','Selezione manuale'):ui('Updates disabled','Invio disattivato'))); ?></p>
    <p>Agent · <?php echo esc_html(!$paired?ui('Not paired','Da abbinare'):($fresh?'Online':ui('Waiting for contact','In attesa di contatto'))); ?> &nbsp; | &nbsp; <?php echo esc_html(ui('Node ·','Nodo ·')); ?> <?php echo esc_html($node); ?></p>
    <p><?php echo esc_html(ui('Last contact','Ultimo contatto')); ?> · <?php echo esc_html(when($seen)); ?><br><?php echo esc_html(ui('Last successful check','Ultima verifica riuscita')); ?> · <?php echo esc_html(when($state['last_ok']??0)); ?></p>
    <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
    <?php wp_nonce_field('mrfm_config'); ?>
    <input type="hidden" name="action" value="mrfm_config">
    <label><?php echo esc_html(ui('Latest','Ultimi')); ?> <input type="number" min="1" max="20" name="limit" value="<?php echo (int)($plan['limit']??5); ?>" style="width:5em"> <?php echo esc_html(ui('public posts','articoli pubblici')); ?></label>
    <button class="button" name="op" value="auto"><?php echo esc_html(ui('Enable automatic updates','Attiva aggiornamenti automatici')); ?></button>
    <button class="button" name="op" value="pause"><?php echo esc_html(ui('Pause','Pausa')); ?></button>
    <p><?php echo esc_html(ui('Automatic updates include edits. Sending a selection switches to manual mode. The latest request wins. Pausing stops future updates and leaves existing copies intact.','La modalità automatica segue anche le modifiche. Il pulsante di pubblicazione sotto l’elenco passa alla selezione manuale. Vale sempre l’ultima richiesta. La pausa ferma i prossimi invii, senza rimuovere le copie esistenti.')); ?></p>
    <details <?php if(!$paired)echo 'open'; ?>><summary style="cursor:pointer"><?php echo esc_html(ui('Connect MR FreeMirror Agent','Collega MR FreeMirror Agent')); ?></summary>
    <p><?php echo esc_html(ui('Agent endpoint','Indirizzo per l’agent')); ?> · <code style="overflow-wrap:anywhere"><?php echo esc_html(admin_url('admin-post.php')); ?></code></p>
    <p><?php echo esc_html(ui('Generate a code and enter it in the device terminal. Generating a new code disconnects the previous agent.','Genera il codice e inseriscilo nel Terminale del dispositivo. Un nuovo codice disconnette quello precedente.')); ?></p>
    <button class="button" name="op" value="pair"><?php echo $paired?ui('Replace code','Sostituisci codice'):ui('Generate pairing code','Genera codice di abbinamento'); ?></button>
    <?php if($paired){ ?><button class="button" name="op" value="revoke"><?php echo esc_html(ui('Revoke and pause','Revoca e metti in pausa')); ?></button><?php } ?>
    </details></form>
    <details><summary style="cursor:pointer;margin-top:12px"><?php echo esc_html(ui('History · last 20 results','Storico · ultimi 20 esiti')); ?></summary>
    <?php if(!$history)echo '<p> '.esc_html(ui('No results yet.','Nessun esito registrato.')).'</p>';
    foreach($history as $row) echo '<p>'.esc_html(when($row['time']).' · '.$labels[$row['status']].' · '.$row['count'].ui(' posts · ',' articoli · ').substr($row['digest'],0,10)).'</p>'; ?>
    </details></div>
    <?php
}
add_action('admin_post_mrfm_config',function(){
    if(!current_user_can('manage_options'))wp_die(ui('Access denied.','Accesso negato.'),'',['response'=>403]);
    check_admin_referer('mrfm_config');
    $op=$_POST['op']??'';
    if($op==='pair'){
        if(!is_ssl())wp_die(ui('HTTPS is required.','Richiesto HTTPS.'));
        $token=bin2hex(random_bytes(32));
        update_option('mrfm_secret',hash('sha256',$token),false);
        delete_option('mrfm_state');
        nocache_headers();
        header('Referrer-Policy: no-referrer');
        header('X-Frame-Options: DENY');
        header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'");
        echo '<!doctype html><html lang="'.ui('en','it').'"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title> '.esc_html(ui('Pair MR FreeMirror','Abbinamento MR FreeMirror')).'</title><body style="font:18px system-ui;max-width:38em;margin:10vh auto;padding:18px"><h1> '.esc_html(ui('Pair your device','Abbina il dispositivo')).'</h1><p> '.esc_html(ui('Paste the code in your terminal. It is shown only once. Keep it private and do not reload this page.','Copia il codice nel Terminale. È riservato e viene mostrato solo adesso. Non inviarlo in chat e non aggiornare questa pagina.')).'</p><code style="overflow-wrap:anywhere;user-select:all">'.esc_html($token).'</code><p><a href="'.esc_url(admin_url('tools.php?page=mr-freemirror')).'"> '.esc_html(ui('Back to MR FreeMirror','Torna a MR FreeMirror')).'</a></p></body></html>';
        exit;
    }
    if($op==='revoke'){delete_option('mrfm_secret');delete_option('mrfm_state');}
    if(in_array($op,['pause','revoke'],true))delete_option('mrfm_plan');
    if($op==='auto')plan('auto',[],(int)($_POST['limit']??5));
    go_back();
});
function payload(){
    $p=get_option('mrfm_plan');
    if(!$p)return ['mode'=>'off','rev'=>''];
    $ids=$p['mode']==='auto'?get_posts(['numberposts'=>$p['limit'],'post_status'=>'publish','has_password'=>false,'fields'=>'ids','orderby'=>['date'=>'DESC','ID'=>'DESC']]):$p['ids'];
    $html=edition($ids);
    $out=['mode'=>$p['mode'],'rev'=>$p['rev']];
    if(is_wp_error($html))return $out+['error'=>$html->get_error_code()==='empty'?'empty':'invalid'];
    return $out+['digest'=>hash('sha256',$html),'count'=>substr_count($html,'<article>'),'html'=>$html];
}
function sync(){
    nocache_headers();
    $secret=get_option('mrfm_secret','');
    $key=$_SERVER['HTTP_X_MR_AGENT']??'';
    if(!is_ssl() || ($_SERVER['REQUEST_METHOD']??'')!=='POST' || !$secret || !hash_equals($secret,hash('sha256',$key))) wp_send_json(['error'=>'denied'],403);
    if(($_POST['channel']??'')==='public')public_check();
    $job=payload();
    $state=get_option('mrfm_state',[]);
    $state['seen']=time();
    $state['up']=($_POST['up']??'')==='1';
    $status=$_POST['status']??'';
    $digest=$job['digest']??'';
    $same=($state['digest']??null)===$digest && ($state['rev']??null)===$job['rev'];
    if($status!==''){
        if($job['mode']==='off'||($_POST['rev']??'')!==$job['rev']||($_POST['digest']??'')!==$digest) wp_send_json(['error'=>'stale'],409);
        if(!in_array($status,['ok','offline','failed','invalid','empty'],true)||($status==='ok'&&(!$digest||!$state['up'])))wp_send_json(['error'=>'invalid'],400);
        if(!$same||($state['status']??'')!==$status){
            $rows=get_option('mrfm_history',[]);
            array_unshift($rows,['time'=>time(),'digest'=>$digest,'count'=>$job['count']??0,'status'=>$status]);
            update_option('mrfm_history',array_slice($rows,0,20),false);
        }
        $state['status']=$status;
        $state['digest']=$digest;
        $state['rev']=$job['rev'];
        if($status==='ok')$state['last_ok']=time();
    }elseif(!$same){
        $state['status']='waiting';
    }
    update_option('mrfm_state',$state,false);
    if($status!=='')wp_send_json(['received'=>true]);
    if($digest!==''&&($_POST['have']??'')===$digest)unset($job['html']);
    wp_send_json($job,200,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES);
}
add_action('admin_post_nopriv_mrfm_sync',__NAMESPACE__.'\\sync');
add_action('admin_post_mrfm_sync',__NAMESPACE__.'\\sync');
