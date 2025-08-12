// Simple autocomplete using jQuery and the api endpoint
$(function(){
  // For student id/name fields that exist on page
  var $studentInput = $('input[name="student_id"]');
  $studentInput.on('input', function(){
    var q = $(this).val();
    var klass = $('select[name="klass"]').val() || "";
    if (q.length < 2) return;
    $.getJSON('/api/search_students', {q: q, klass: klass}, function(data){
      // raw suggestion: show first match's student_id (simple UX)
      if (data.length > 0){
        // create a simple dropdown list under input
        var list = $('<div class="list-group position-absolute" style="z-index:9999; max-width:400px;"></div>');
        data.forEach(function(item){
          var el = $('<a href="#" class="list-group-item list-group-item-action"></a>');
          el.text(item.student_id + ' — ' + item.name);
          el.on('click', function(e){
            e.preventDefault();
            $('input[name="student_id"]').val(item.student_id);
            $('.list-group').remove();
          });
          list.append(el);
        });
        $('.list-group').remove();
        $(list).insertAfter($studentInput);
      } else {
        $('.list-group').remove();
      }
    });
  });
  // hide suggestion on click elsewhere
  $(document).on('click', function(e){
    if (!$(e.target).closest('input[name="student_id"]').length){
      $('.list-group').remove();
    }
  });

  // Export Excel button in reports page
  $('#exportExcel').on('click', function(e){
    e.preventDefault();
    var start = $('input[name="start_date"]').val();
    var end = $('input[name="end_date"]').val();
    var klass = $('select[name="klass"]').val();
    var url = '/export/excel?';
    if (start) url += 'start=' + encodeURIComponent(start) + '&';
    if (end) url += 'end=' + encodeURIComponent(end) + '&';
    if (klass) url += 'klass=' + encodeURIComponent(klass) + '&';
    window.location = url;
  });
});
