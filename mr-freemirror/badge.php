<?php
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;

function badge_fields(){
    return [
        'variant'=>['standard','minimal','extended','project'],
        'theme'=>['light','dark'], 'size'=>['medium','small','large'],
        'lang'=>['auto','it','en'], 'qr'=>['0','1'], 'credit'=>['0','1'],
        'footer'=>['0','1'], 'project_footer'=>['0','1']
    ];
}
function badge_defaults(){
    $d=['contract'=>'','verified'=>'','project'=>''];
    foreach(badge_fields() as $key=>$values)$d[$key]=$values[0];
    return $d;
}
function badge_config(){
    $saved=get_option('mrfm_badge',null);
    if(is_array($saved))return array_merge(badge_defaults(),$saved);
    return badge_defaults();
}
function badge_contract($id){
    return is_string($id)&&preg_match('/^[1-9A-HJ-NP-Za-km-z]{43,44}$/D',$id);
}
function badge_render($args=[]){
    $s=badge_config();
    foreach(badge_fields() as $k=>$values){
        if(isset($args[$k])&&in_array($args[$k],$values,true))$s[$k]=$args[$k];
    }
    $it=$s['lang']==='it'||($s['lang']==='auto'&&substr(get_locale(),0,2)==='it');
    $project=$s['variant']==='project';
    $extended=$s['variant']==='extended';
    if($project?!$s['project']:!badge_contract($s['contract']))return '';
    $url=$project?$s['project']:'https://freenet.org/open?via=browser#'.$s['contract'].'/';
    $title=$project?'MR FreeMirror for Freenet':($it?'Leggi su Freenet':'Read on Freenet');
    $sub=$project?($it?'Progetto indipendente · Alpha':'Independent project · Alpha'):($it?'Edizione testuale':'Text edition');
    $dark=$s['theme']==='dark';
    $fg=$dark?'#f7fafc':'#132d42';
    $accent=$dark?'#8ae0cf':'#00675e';
    $bg=$dark?'#112638':'#fff';
    $line=$dark?'#405669':'#cbd7dc';
    $size=['small'=>13,'medium'=>15,'large'=>17][$s['size']];
    $card="display:inline-block;vertical-align:middle;box-sizing:border-box;max-width:100%;font:400 {$size}px/1.35 system-ui,sans-serif;letter-spacing:normal;text-transform:none;text-align:center;color:$fg;background:$bg;border:1px solid $line;border-radius:12px;padding:0.45em 0.9em;overflow-wrap:anywhere";
    $out='<span class="mrfm-card" lang="'.($it?'it':'en').'" style="'.esc_attr($card).'">';
    $out.='<a class="mrfm-link" rel="noreferrer" href="'.esc_url($url).'" style="display:flex;align-items:center;gap:.65em;min-height:36px;color:'.$fg.';font:inherit;text-decoration:none;text-align:left">';
    $out.='<svg aria-hidden="true" focusable="false" width="27" height="27" viewBox="0 0 32 32" style="flex:none;color:'.$accent.'" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"><path d="M4 23V7l9 6v14zm24 0V7l-9 6v14zM4 7l12-5 12 5"/><circle cx="16" cy="3" r="2" fill="currentColor"/></svg>';
    $out.='<span><span style="display:block;font-weight:700">'.esc_html($title).'</span>';
    if($s['variant']!=='minimal')$out.='<span style="display:block;font-size:.81em;color:'.$accent.'">'.esc_html($sub).'</span>';
    $out.='</span><span aria-hidden="true" style="color:'.$accent.'">→</span></a>';
    if($extended&&$s['verified']){
        $day=$it?implode('/',array_reverse(explode('-',$s['verified']))):$s['verified'];
        $out.='<span style="display:block;font-size:.8em;margin-top:.4em">'.($it?'Verifica pubblica del ':'Public check on ').esc_html($day).'</span>';
    }
    if($extended&&$s['qr']==='1'){
        wp_enqueue_script('mrfm-qr',plugins_url('badge-qr.js',__FILE__),[], '0.4.0', true);
        $out.='<span class="mrfm-qr" aria-hidden="true"></span>';
    }
    if(!$project&&$s['credit']==='1'){
        $credit='Powered by MR FreeMirror';
        if($s['project'])$credit='<a style="color:inherit" href="'.esc_url($s['project']).'">'.$credit.'</a>';
        $out.='<span style="display:block;font-size:.77em;margin-top:.4em;color:'.$accent.'">'.$credit.'</span>';
    }
    return $out.'</span>';
}
add_shortcode('mr_freemirror_badge',__NAMESPACE__.'\\badge_render');
add_action('wp_footer',function(){
    if(is_admin()||is_feed())return;
    $s=badge_config();$badges='';
    if($s['footer']==='1')$badges.=badge_render();
    if($s['project_footer']==='1'&&($s['footer']!=='1'||$s['variant']!=='project'))$badges.=badge_render(['variant'=>'project']);
    if($badges)echo '<div class="mrfm-footer" style="display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:12px;padding:16px;box-sizing:border-box;width:100%">'.$badges.'</div>';
},9);

function badge_panel(){
    $s=badge_config();
    echo '<details style="margin:22px 0;padding:16px;background:white;border:1px solid #ccd0d4"><summary style="cursor:pointer"><strong>Badge · Freenet</strong></summary>';
    echo '<p>'.esc_html(ui('Use a public contract ID only. Dates are entered manually after remote verification. Clear the date when updating the edition.','Usa solo l’identificativo pubblico. Inserisci la data dopo una verifica remota e cancellala quando aggiorni l’edizione.')).'</p>';
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="mrfm_save_badge">';
    wp_nonce_field('mrfm_save_badge');
    foreach(['contract'=>['text',ui('Public contract ID','ID contratto pubblico')],'verified'=>['date',ui('Last remote check','Ultima verifica remota')],'project'=>['url',ui('Project page (HTTPS)','Pagina del progetto (HTTPS)')]] as $key=>[$type,$name]){
        echo '<p><label>'.esc_html($name).' <input style="width:100%;max-width:540px" type="'.$type.'" name="'.$key.'" value="'.esc_attr($s[$key]).'"></label></p>';
    }
    $labels=['variant'=>ui('Style','Stile'),'theme'=>ui('Theme','Tema'),'size'=>ui('Size','Dimensione'),'lang'=>ui('Language','Lingua'),'qr'=>ui('QR (extended)','QR (esteso)'),'credit'=>'Powered by MR FreeMirror','footer'=>ui('Automatic footer','Footer automatico'),'project_footer'=>ui('Project badge in footer','Badge del progetto nel footer')];
    $names=['0'=>ui('No','No'),'1'=>ui('Yes','Sì'),'light'=>ui('Light','Chiaro'),'dark'=>ui('Dark','Scuro'),'small'=>ui('Small','Piccolo'),'medium'=>ui('Medium','Medio'),'large'=>ui('Large','Grande'),'extended'=>ui('Extended','Esteso'),'minimal'=>ui('Minimal','Minimale'),'project'=>ui('Project','Progetto'),'it'=>'Italiano','en'=>'English'];
    foreach(badge_fields() as $k=>$values){
        echo '<label style="display:inline-block;margin:5px 16px 8px 0">'.esc_html($labels[$k]).' <select name="'.$k.'">';
        foreach($values as $v)echo '<option value="'.$v.'" '.selected($v,$s[$k],false).'>'.esc_html($names[$v]??ucfirst($v)).'</option>';
        echo '</select></label>';
    }
    submit_button(ui('Save badge','Salva badge'));
    echo '</form><p><code>[mr_freemirror_badge]</code> · <code>[mr_freemirror_badge variant="extended" qr="1"]</code></p>'.badge_render().' '.badge_render(['variant'=>'project']).'</details>';
}
add_action('admin_post_mrfm_save_badge',function(){
    if(!current_user_can('manage_options'))wp_die('Forbidden','',['response'=>403]);
    check_admin_referer('mrfm_save_badge');
    $s=badge_defaults();
    foreach($s as $k=>$default){
        if(!isset($_POST[$k])||!is_string($_POST[$k]))wp_die('Invalid field');
        $s[$k]=trim(wp_unslash($_POST[$k]));
    }
    foreach(badge_fields() as $k=>$values)if(!in_array($s[$k],$values,true))wp_die('Invalid field');
    if($s['contract']!==''&&!badge_contract($s['contract']))wp_die(ui('Check the contract ID.','Controlla l’ID del contratto.'));
    $date=$s['verified'];
    if($date!==''&&(!preg_match('/^(\d{4})-(\d{2})-(\d{2})$/D',$date,$m)||!checkdate($m[2],$m[3],$m[1])||$date>current_time('Y-m-d')))wp_die(ui('Invalid date','Data non valida'));
    if($s['project']!==''&&(!filter_var($s['project'],FILTER_VALIDATE_URL)||wp_parse_url($s['project'],PHP_URL_SCHEME)!=='https'||wp_parse_url($s['project'],PHP_URL_USER)!==null))wp_die('HTTPS URL required');
    if($s['contract']!==badge_config()['contract'])$s['verified']='';
    update_option('mrfm_badge',$s,false);
    go_back();
});
