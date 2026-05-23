package com.ruoyi.system.mapper;

import java.util.ArrayList;
import java.util.List;
import com.ruoyi.system.domain.AnaForm;
import org.springframework.stereotype.Component;

/**
 * 诊断单，字段待定Mapper接口
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
@Component
public interface AnaFormMapper 
{
    /**
     * 查询诊断单，字段待定
     * 
     * @param id 诊断单，字段待定主键
     * @return 诊断单，字段待定
     */
    public AnaForm selectAnaFormById(Long id);

    /**
     * 查询诊断单，字段待定列表
     * 
     * @param anaForm 诊断单，字段待定
     * @return 诊断单，字段待定集合
     */
    public List<AnaForm> selectAnaFormList(AnaForm anaForm);

    /**
     * 新增诊断单，字段待定
     * 
     * @param anaForm 诊断单，字段待定
     * @return 结果
     */
    public int insertAnaForm(AnaForm anaForm);

    /**
     * 修改诊断单，字段待定
     * 
     * @param anaForm 诊断单，字段待定
     * @return 结果
     */
    public int updateAnaForm(AnaForm anaForm);

    /**
     * 删除诊断单，字段待定
     * 
     * @param id 诊断单，字段待定主键
     * @return 结果
     */
    public int deleteAnaFormById(Long id);

    /**
     * 批量删除诊断单，字段待定
     * 
     * @param ids 需要删除的数据主键集合
     * @return 结果
     */
    public int deleteAnaFormByIds(Long[] ids);

    void saveList(ArrayList<AnaForm> list);

    void deleteAnaFormByList(List<Long> formIds);
}
